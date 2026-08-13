import streamlit as st

from src.constants import (
    AGENCIES,
    PRODUCT_CATEGORIES,
    DATA_TYPES_TOUCHED,
    VENDORS,
    VENDOR_PRIOR_INCIDENTS,
)
from src.scoring_model import score_request
from src.storage import add_request
from src.text_utils import completeness_score

st.set_page_config(page_title="Submit a Request", page_icon="➕", layout="wide")
st.title("➕ Submit a Purchase Request")
st.caption(
    "Every software purchase request goes through this form — not just ones you already "
    "think of as “AI.” The first question applies to everything."
)

agency_names = [a[0] for a in AGENCIES]
agency_size_lookup = dict(AGENCIES)

if "disclosure_answer" not in st.session_state:
    st.session_state.disclosure_answer = None

st.markdown("### Step 1 — AI Disclosure Check (required for every request)")
with st.form("disclosure_form"):
    agency_name = st.selectbox("Requesting agency", agency_names)
    product_name = st.text_input("Product / software name", placeholder="e.g. CaseFlow Pro")
    vendor_name = st.selectbox("Vendor", VENDORS)

    st.markdown(
        "**Does this product use AI or machine learning in any way — including features the "
        "vendor added to a product you already use?**"
    )
    st.caption(
        "Not sure? That's a normal answer. Look for: words like “smart,” “predictive,” "
        "or “GenAI” in the product description; a chatbot or auto-generated content; anything "
        "that scores, ranks, or flags records automatically; or contract language mentioning "
        "“model updates” or “training data.” When in doubt, answer **Not sure**."
    )
    disclosure_answer = st.radio(
        "Disclosure answer",
        ["No — this product does not use AI/ML", "Not sure", "Yes — this product uses AI/ML"],
        index=None,
        label_visibility="collapsed",
    )

    disclosure_submitted = st.form_submit_button("Continue")

if disclosure_submitted:
    if not product_name:
        st.error("Enter a product name before continuing.")
    elif disclosure_answer is None:
        st.error("Please answer the disclosure question.")
    else:
        st.session_state.disclosure_answer = disclosure_answer
        st.session_state.agency_name = agency_name
        st.session_state.product_name = product_name
        st.session_state.vendor_name = vendor_name

if st.session_state.disclosure_answer == "No — this product does not use AI/ML":
    st.success(
        "No further AI-specific review is required based on this answer. This request has been "
        "logged. If you're not fully confident in this answer, resubmit choosing **Not sure** "
        "instead — that costs one extra question, not a full review."
    )
    st.info(
        "In a real deployment, “No” answers would still be periodically spot-audited against "
        "vendor contract language, since this is exactly the self-report gap the disclosure step "
        "exists to catch."
    )

elif st.session_state.disclosure_answer in ("Not sure", "Yes — this product uses AI/ML"):
    st.markdown("---")
    st.markdown("### Step 2 — Risk Questionnaire")
    st.caption(
        f"Submitting for **{st.session_state.product_name}** ({st.session_state.vendor_name}), "
        f"requested by **{st.session_state.agency_name}**."
    )

    with st.form("questionnaire_form"):
        product_category = st.selectbox("Product category", [c for c in PRODUCT_CATEGORIES if c != "Standard Software, No AI Disclosed"])

        data_types_touched = st.multiselect(
            "What data does this product touch? (select all that apply)",
            DATA_TYPES_TOUCHED,
            help="Selecting any of the first five categories automatically routes this request to "
                 "mandatory full human review, regardless of any score below.",
        )

        vendor_disclosed_testing = st.radio(
            "Did the vendor disclose bias/accuracy testing results?", ["Yes", "No", "Unclear"], index=None
        )

        vendor_description = st.text_area(
            "Paste or summarize the vendor's description of testing, data sources, and oversight practices",
            height=120,
            placeholder="e.g. Model is retrained quarterly on de-identified training data; "
                        "false positive/negative rates reviewed by our team; human review required "
                        "before any adverse action...",
        )

        human_in_loop_planned = st.radio(
            "Will a human review outputs before any decision is made using this tool?", ["Yes", "No"], index=None
        )

        deployment_scope = st.select_slider(
            "Planned deployment scope", options=["Pilot", "Single-Agency", "Statewide"]
        )

        prior_incidents = VENDOR_PRIOR_INCIDENTS.get(st.session_state.get("vendor_name", ""), 0)
        st.caption(
            f"ℹ️ **{st.session_state.get('vendor_name', 'This vendor')}** has "
            f"**{prior_incidents}** prior flagged incident(s) on record across Alabama agencies "
            f"(auto-populated, not self-reported)."
        )

        questionnaire_submitted = st.form_submit_button("Submit for Screening", type="primary")

    if questionnaire_submitted:
        if vendor_disclosed_testing is None or human_in_loop_planned is None:
            st.error("Please answer all questions before submitting.")
        else:
            doc_score = completeness_score(vendor_description)
            result = score_request(
                agency_size=agency_size_lookup[st.session_state.agency_name],
                product_category=product_category,
                data_types_touched=data_types_touched,
                vendor_disclosed_testing=(vendor_disclosed_testing == "Yes"),
                documentation_completeness=doc_score,
                human_in_loop_planned=(human_in_loop_planned == "Yes"),
                deployment_scope=deployment_scope,
                prior_vendor_incidents=prior_incidents,
            )

            record = {
                "agency_name": st.session_state.agency_name,
                "agency_size": agency_size_lookup[st.session_state.agency_name],
                "product_name": st.session_state.product_name,
                "vendor_name": st.session_state.vendor_name,
                "product_category": product_category,
                "data_types_touched": data_types_touched,
                "vendor_disclosed_testing": vendor_disclosed_testing,
                "documentation_completeness": doc_score,
                "human_in_loop_planned": human_in_loop_planned,
                "deployment_scope": deployment_scope,
                "prior_vendor_incidents": prior_incidents,
                "vendor_description": vendor_description,
                "tier": result.tier,
                "probabilities": {k: round(float(v), 3) for k, v in result.probabilities.items()},
                "top_factors": result.top_factors,
            }
            add_request(record)

            st.markdown("---")
            if result.is_tier0:
                st.error(f"### Result: {result.tier}")
                st.markdown(
                    "This request touches a Tier 0 category. It is **automatically routed to full "
                    "human review** — no score was computed, and none would have changed this outcome."
                )
            else:
                color = {"Low": st.success, "Medium": st.warning, "High": st.error}[result.tier]
                color(f"### Result: {result.tier} risk")
                st.markdown("**Why:**")
                for f in result.top_factors:
                    st.markdown(f"- {f}")
                st.caption(
                    "This score is advisory only. It orders the review queue; it does not approve "
                    "or deny this request. See the reviewer dashboard for what happens next."
                )
                st.progress(doc_score / 100, text=f"Vendor documentation completeness: {doc_score}/100")

            st.page_link("pages/2_Reviewer_Dashboard.py", label="→ View this request in the reviewer dashboard")
else:
    st.info("Answer the disclosure question above to continue.")
