import streamlit as st
import pandas as pd

from src.storage import load_requests
from src.scoring_model import train_and_save_model, MODEL_PATH

st.set_page_config(page_title="AI Procurement Risk Screening", page_icon="🛡️", layout="wide")

if not MODEL_PATH.exists():
    with st.spinner("First run: training the demonstration model on synthetic data..."):
        train_and_save_model()

st.warning(
    "**This is a fictional portfolio / demonstration project.** It is inspired by a graduate "
    "policy-analysis assignment about AI procurement governance and is **not affiliated with, "
    "endorsed by, or built for the State of Alabama or the Alabama Office of Information "
    "Technology.** All agency names are real for realism; all requests, vendors, and scores "
    "are synthetic.",
    icon="⚠️",
)

st.title("🛡️ AI Procurement Risk Screening")
st.subheader("A two-tier triage system for reviewing AI/ML purchases before they're signed")

col1, col2 = st.columns([3, 2])

with col1:
    st.markdown(
        """
### The design principle

Machine learning is used here for **triage only** — it never approves or denies a purchase.
A short model score just helps a small review team decide what to look at first. Two rules sit
around it, enforced in code, not just policy:

- **Tier 0 — Hard gate, no model involved.** Any request touching benefits eligibility, criminal
  justice, child welfare, biometric data, or health data is *always* routed to full human review,
  regardless of anything a model would say.
- **Disclosure-first design.** Every request — not just ones someone already recognizes as
  "AI" — passes through a short disclosure check first, because vendors often embed AI into
  products without agencies realizing it.
- **Tier 1 — ML-assisted triage, advisory only.** Everything else gets a Low / Medium / High
  score that orders the review queue. The score never makes the call — a human always does, and
  every score is visible and appealable in the reviewer dashboard.
        """
    )
    st.page_link("pages/1_Submit_a_Request.py", label="➕ Submit a request", icon="➕")
    st.page_link("pages/2_Reviewer_Dashboard.py", label="📋 Open the reviewer dashboard", icon="📋")
    st.page_link("pages/3_About_This_Tool.py", label="ℹ️ Read the methodology & limitations", icon="ℹ️")

with col2:
    st.markdown("#### Live request queue")
    requests = load_requests()
    if requests:
        df = pd.DataFrame(requests)
        tier_counts = df["tier"].value_counts()
        for tier in ["Tier 0 — Mandatory Full Review", "High", "Medium", "Low"]:
            if tier in tier_counts:
                st.metric(tier, int(tier_counts[tier]))
        st.caption(f"{len(df)} request(s) submitted this session. Go to the dashboard to review them.")
    else:
        st.info("No requests submitted yet. Try the intake form to see the workflow end to end.")

st.divider()
st.caption(
    "Built as a follow-on to a graduate capstone on data-driven policy interventions. "
    "See the About page for the full methodology, data sources, and known limitations."
)
