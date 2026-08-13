"""
Synthetic data generator for the AI Procurement Risk Screening demo.

Generates a fictional population of historical procurement requests used to
train the Tier 1 triage model. Two important design choices, mirroring the
real policy scenario this demo is based on:

1. Tier 0 categories (benefits eligibility, criminal justice, child welfare,
   biometric data, health data) are ALWAYS routed to mandatory human review by
   a rule, never by the model. So the training population for the ML model
   only includes requests that would actually reach Tier 1 in production --
   we don't train on cases the model will never be asked to score.

2. In the real scenario, the honest starting point is ~40 informal historical
   reviews -- far too little to train a reliable model, which is exactly why
   the policy design keeps ML advisory-only with mandatory human review of
   every score for the first six months. This generator produces a larger
   synthetic population (~600 rows) so the demo model is legible and the app
   is fun to use, but the "cold start" limitation is called out explicitly in
   the About page and README rather than hidden.
"""

import random
import numpy as np
import pandas as pd

from src.constants import AGENCIES, PRODUCT_CATEGORIES, VENDORS

RNG_SEED = 42


def _blast_radius_points(scope: str) -> int:
    return {"Pilot": 0, "Single-Agency": 5, "Statewide": 15}[scope]


def _agency_capacity_adjustment(size: str) -> int:
    # Smaller agencies historically have less internal review capacity --
    # modeled here as a small upward risk adjustment, echoing the equity
    # concern from the policy scenario (not a judgment about the agency,
    # a reflection of thinner in-house oversight).
    return {"large": 0, "medium": 2, "small": 5}[size]


def generate_historical_population(n=600, seed=RNG_SEED) -> pd.DataFrame:
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    rows = []
    non_tier0_categories = ["Financial / Payment Data", "Personally Identifiable Information (PII)", "Public / Non-Sensitive Data"]
    scopes = ["Pilot", "Single-Agency", "Statewide"]

    for i in range(n):
        agency_name, agency_size = rng.choice(AGENCIES)
        product_category = rng.choice([c for c in PRODUCT_CATEGORIES if c != "Standard Software, No AI Disclosed"])
        vendor_name = rng.choice(VENDORS)

        data_type = rng.choices(non_tier0_categories, weights=[0.3, 0.4, 0.3])[0]
        touches_financial = data_type == "Financial / Payment Data"
        touches_pii = data_type == "Personally Identifiable Information (PII)"

        vendor_disclosed_testing = np_rng.random() < 0.45
        documentation_completeness = int(np.clip(np_rng.normal(55, 22), 5, 100))
        human_in_loop_planned = np_rng.random() < 0.55
        deployment_scope = rng.choices(scopes, weights=[0.4, 0.35, 0.25])[0]
        prior_vendor_incidents = np_rng.choice([0, 0, 0, 1, 1, 2, 3], p=[0.45, 0.15, 0.1, 0.13, 0.09, 0.05, 0.03])

        risk_score = (
            (15 if touches_financial else 0)
            + (10 if touches_pii else 0)
            + (20 if not vendor_disclosed_testing else 0)
            + (100 - documentation_completeness) * 0.25
            + (15 if not human_in_loop_planned else 0)
            + _blast_radius_points(deployment_scope)
            + prior_vendor_incidents * 12
            + _agency_capacity_adjustment(agency_size)
            + np_rng.normal(0, 8)
        )

        if risk_score < 32:
            risk_tier = "Low"
        elif risk_score < 58:
            risk_tier = "Medium"
        else:
            risk_tier = "High"

        rows.append(
            {
                "request_id": f"HIST-{i+1:04d}",
                "agency_name": agency_name,
                "agency_size": agency_size,
                "product_category": product_category,
                "vendor_name": vendor_name,
                "data_type_touched": data_type,
                "vendor_disclosed_testing": vendor_disclosed_testing,
                "documentation_completeness": documentation_completeness,
                "human_in_loop_planned": human_in_loop_planned,
                "deployment_scope": deployment_scope,
                "prior_vendor_incidents": int(prior_vendor_incidents),
                "risk_score_underlying": round(float(risk_score), 1),
                "risk_tier": risk_tier,
            }
        )

    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = generate_historical_population()
    print(df["risk_tier"].value_counts())
    print(df.head())
