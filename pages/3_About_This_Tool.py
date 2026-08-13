import joblib
import pandas as pd
import plotly.express as px
import streamlit as st

from src.scoring_model import MODEL_PATH, train_and_save_model

st.set_page_config(page_title="About This Tool", page_icon="ℹ️", layout="wide")
st.title("ℹ️ Methodology, Design Principles & Limitations")

st.warning(
    "**Fictional demo project.** Not affiliated with, endorsed by, or built for the State of "
    "Alabama or the Alabama Office of Information Technology. Built as a portfolio piece "
    "extending a graduate policy-analysis assignment on AI procurement governance.",
    icon="⚠️",
)

st.markdown(
    """
## Where this came from

This tool is a working prototype of an intervention proposed in a graduate capstone project:
a two-tier system for screening AI/ML software purchases before agencies sign contracts for
them, designed around a real problem — a state technology office with general IT governance
authority but no AI-specific review process, and too few staff to manually vet every purchase.

The policy scenario deliberately built in genuine trade-offs with no clean answer: thin
training data, unverifiable vendor self-reports, uneven capacity across agencies of different
sizes, and the fact that vendors often embed AI into products without agencies realizing it.
This app is an attempt to make those trade-offs concrete rather than abstract, by actually
building the mechanism and letting its limitations show up in the interface instead of a
slide deck.

## Architecture

```
 Every purchase request
          │
          ▼
 ┌─────────────────────────┐
 │  Disclosure Gate         │   2 questions, mandatory on every request —
 │  (rule-based)            │   not just ones already flagged "AI"
 └──────────┬───────────────┘
            │ AI disclosed / not sure
            ▼
 ┌─────────────────────────┐
 │  Tier 0 Hard Gate        │   Benefits eligibility, criminal justice,
 │  (rule-based, NO model)  │   child welfare, biometric, or health data
 └──────────┬───────────────┘   → ALWAYS full human review. No exceptions.
            │ not a Tier 0 category
            ▼
 ┌─────────────────────────┐
 │  Tier 1 ML Triage        │   RandomForest → Low / Medium / High
 │  (advisory only)         │   Orders the queue. Never approves/denies.
 └──────────┬───────────────┘
            │
            ▼
 ┌─────────────────────────┐
 │  Human Reviewer          │   Approve / Escalate / Request More Info
 │  (always the final say)  │   Every decision logged with reviewer notes.
 └─────────────────────────┘
```

The Tier 0 gate and the ML model are **deliberately separate code paths.** The model is never
even called for a Tier 0 request — this isn't just a policy promise, it's enforced in
`src/scoring_model.py::check_tier0_gate()`, which runs before the model is loaded.
    """
)

st.divider()
st.markdown("## Model card")

if not MODEL_PATH.exists():
    train_and_save_model()
bundle = joblib.load(MODEL_PATH)

mc1, mc2 = st.columns([1, 1])
with mc1:
    st.markdown(
        f"""
- **Algorithm:** Random Forest classifier (scikit-learn), 200 trees, max depth 8
- **Training population:** {bundle['n_training_rows']} synthetic historical requests
- **Held-out accuracy:** {bundle['accuracy']:.1%} (3-class problem; random baseline is 33%)
- **Classes:** Low / Medium / High (Tier 0 cases are excluded from training by design — the
  model never sees data it will never be asked to score in production)
- **Explainability:** simplified local factor list, not SHAP/LIME (see below)
        """
    )
with mc2:
    imp_df = pd.DataFrame(
        {"feature": list(bundle["importances"].keys())[:8], "importance": list(bundle["importances"].values())[:8]}
    )
    fig = px.bar(imp_df, x="importance", y="feature", orientation="h", title="Top 8 global feature importances")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=320, margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.markdown(
    """
## Known limitations (read before trusting this in the real world)

This is a demo, and it should be trusted exactly as much as that implies:

- **The training data is synthetic.** It was generated from a hand-specified weighted risk
  formula, not real procurement outcomes. It cannot tell you anything about actual risk
  patterns in real AI procurement — only that a model *can* learn a consistent pattern when
  one exists, which is the more modest claim this demo is actually making.
- **The cold-start problem is real and this demo papers over it.** The policy scenario this
  tool is based on starts from roughly 40 real historical reviews — far too few to train a
  model responsibly, which is exactly why the original design keeps every score human-reviewed
  for the first six months. This demo trains on 600 synthetic rows so the model is legible and
  the app is usable; a production version would need to earn its way up from a much smaller,
  much noisier starting point.
- **No fairness/bias testing across protected classes has been performed**, because there is no
  real demographic data attached to this synthetic dataset. Before any version of this ran on
  real procurement decisions, it would need bias testing across agency size, region, and the
  populations affected by the software being screened — not just accuracy metrics.
- **Explainability here is simplified**, not SHAP/LIME-based. It's a small rule layer on top of
  the model's global feature importances, applied per request. That's a reasonable interpretability
  trade-off for a lightweight demo, but a production system operating in a government
  accountability context would need rigorous local explanations, not an approximation.
- **The vendor incident counts, agency list, and product categories are illustrative.** Agency
  names are real Alabama state agencies (used for realism); the incidents, vendors, and every
  submitted request are entirely fictional.
    """
)
