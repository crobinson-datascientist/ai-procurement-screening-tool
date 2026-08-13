"""
Scoring logic for the AI Procurement Risk Screening demo.

Two deliberately separate mechanisms, matching the policy design:

  Tier 0 (rule-based, no ML): if a request touches benefits eligibility,
  criminal justice, child welfare, biometric data, or health data, it is
  ALWAYS routed to mandatory full human review. No model is involved, no
  score is computed, no exception exists. This function runs first, and if
  it triggers, the ML model is never called.

  Tier 1 (ML-assisted triage, advisory only): a RandomForestClassifier
  trained on the synthetic historical population predicts Low / Medium /
  High. The prediction is a queue-ordering signal only -- it does not
  approve or deny anything, and every score can be escalated or appealed by
  a human reviewer in the dashboard.
"""

from dataclasses import dataclass, field
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

from src.constants import TIER0_TRIGGER_CATEGORIES, TIER0_LABEL
from src.data_generator import generate_historical_population

MODEL_PATH = Path(__file__).resolve().parent.parent / "data" / "model.joblib"

FEATURE_COLUMNS = [
    "agency_size",
    "product_category",
    "data_type_touched",
    "vendor_disclosed_testing",
    "documentation_completeness",
    "human_in_loop_planned",
    "deployment_scope",
    "prior_vendor_incidents",
]

CATEGORICAL_COLUMNS = ["agency_size", "product_category", "data_type_touched", "deployment_scope"]
BOOLEAN_COLUMNS = ["vendor_disclosed_testing", "human_in_loop_planned"]
NUMERIC_COLUMNS = ["documentation_completeness", "prior_vendor_incidents"]


def check_tier0_gate(data_types_touched: list[str]) -> bool:
    """Returns True if ANY selected data type is a Tier 0 trigger category.
    This is a pure rule -- no model involved, by design."""
    return any(dt in TIER0_TRIGGER_CATEGORIES for dt in data_types_touched)


def _encode_features(df: pd.DataFrame) -> pd.DataFrame:
    encoded = df.copy()
    for col in BOOLEAN_COLUMNS:
        encoded[col] = encoded[col].astype(int)
    encoded = pd.get_dummies(encoded, columns=CATEGORICAL_COLUMNS)
    return encoded


def train_and_save_model(n_samples: int = 600, seed: int = 42) -> dict:
    """Trains the Tier 1 model on the NON-Tier-0 synthetic population only --
    the model never sees Tier 0 cases in training because it will never be
    asked to score them in production. Saves the trained pipeline + feature
    schema to disk. Returns evaluation metrics."""
    df = generate_historical_population(n=n_samples, seed=seed)
    # data_generator already excludes Tier 0 categories from data_type_touched,
    # so no additional filtering is needed here -- this population IS the
    # Tier 1-eligible population by construction.

    X_raw = df[FEATURE_COLUMNS]
    y = df["risk_tier"]

    X_encoded = _encode_features(X_raw)
    feature_names = list(X_encoded.columns)

    X_train, X_test, y_train, y_test = train_test_split(
        X_encoded, y, test_size=0.2, random_state=seed, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=200, max_depth=8, min_samples_leaf=5, random_state=seed
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    report = classification_report(y_test, y_pred, output_dict=True)
    accuracy = accuracy_score(y_test, y_pred)

    importances = dict(zip(feature_names, clf.feature_importances_))
    importances = dict(sorted(importances.items(), key=lambda kv: kv[1], reverse=True))

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": clf,
            "feature_names": feature_names,
            "class_labels": list(clf.classes_),
            "importances": importances,
            "accuracy": accuracy,
            "n_training_rows": len(df),
        },
        MODEL_PATH,
    )

    return {"accuracy": accuracy, "report": report, "importances": importances, "n_rows": len(df)}


@dataclass
class ScoringResult:
    tier: str
    is_tier0: bool
    probabilities: dict = field(default_factory=dict)
    top_factors: list = field(default_factory=list)


def _load_bundle():
    if not MODEL_PATH.exists():
        train_and_save_model()
    return joblib.load(MODEL_PATH)


def score_request(
    agency_size: str,
    product_category: str,
    data_types_touched: list[str],
    vendor_disclosed_testing: bool,
    documentation_completeness: int,
    human_in_loop_planned: bool,
    deployment_scope: str,
    prior_vendor_incidents: int,
) -> ScoringResult:
    """Runs the full two-tier logic on a single request. Tier 0 gate runs
    first and, if triggered, the model is never invoked."""

    if check_tier0_gate(data_types_touched):
        return ScoringResult(tier=TIER0_LABEL, is_tier0=True)

    bundle = _load_bundle()
    clf = bundle["model"]
    feature_names = bundle["feature_names"]

    # Non-Tier-0 requests use the highest-signal remaining data type for the
    # categorical feature (Financial > PII > Public), matching how the
    # training population was constructed.
    if "Financial / Payment Data" in data_types_touched:
        data_type_for_model = "Financial / Payment Data"
    elif "Personally Identifiable Information (PII)" in data_types_touched:
        data_type_for_model = "Personally Identifiable Information (PII)"
    else:
        data_type_for_model = "Public / Non-Sensitive Data"

    row = pd.DataFrame(
        [
            {
                "agency_size": agency_size,
                "product_category": product_category,
                "data_type_touched": data_type_for_model,
                "vendor_disclosed_testing": vendor_disclosed_testing,
                "documentation_completeness": documentation_completeness,
                "human_in_loop_planned": human_in_loop_planned,
                "deployment_scope": deployment_scope,
                "prior_vendor_incidents": prior_vendor_incidents,
            }
        ]
    )
    encoded = _encode_features(row)
    # Align columns to the training schema (missing dummy columns = 0)
    encoded = encoded.reindex(columns=feature_names, fill_value=0)

    proba = clf.predict_proba(encoded)[0]
    class_labels = bundle["class_labels"]
    prob_map = dict(zip(class_labels, proba))
    tier = max(prob_map, key=prob_map.get)

    # Lightweight, dependency-free local "explanation": for each of the top
    # globally-important features, note whether this request's value pushes
    # risk up or down relative to the training population's typical case.
    # (A production system would use SHAP/LIME for rigorous local
    # attribution -- see README for why this simplified version was chosen
    # for the demo.)
    top_factors = []
    risk_signals = {
        "vendor_disclosed_testing": (not vendor_disclosed_testing, "Vendor did not disclose testing results"),
        "human_in_loop_planned": (not human_in_loop_planned, "No human-in-the-loop planned in deployment"),
        "documentation_completeness": (documentation_completeness < 40, "Vendor documentation is sparse"),
        "prior_vendor_incidents": (prior_vendor_incidents > 0, f"Vendor has {prior_vendor_incidents} prior flagged incident(s)"),
        "deployment_scope": (deployment_scope == "Statewide", "Statewide deployment scope increases blast radius"),
    }
    for _, (triggered, label) in risk_signals.items():
        if triggered:
            top_factors.append(label)
    if not top_factors:
        top_factors.append("No major risk signals detected in the submitted answers")

    return ScoringResult(tier=tier, is_tier0=False, probabilities=prob_map, top_factors=top_factors)


if __name__ == "__main__":
    metrics = train_and_save_model()
    print(f"Trained on {metrics['n_rows']} synthetic historical rows")
    print(f"Held-out accuracy: {metrics['accuracy']:.2%}")
    print("Top feature importances:")
    for name, imp in list(metrics["importances"].items())[:8]:
        print(f"  {name}: {imp:.3f}")
