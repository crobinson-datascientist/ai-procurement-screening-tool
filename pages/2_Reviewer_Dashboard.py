import pandas as pd
import plotly.express as px
import streamlit as st

from src.storage import load_requests, queue_sorted, update_request_status

st.set_page_config(page_title="Reviewer Dashboard", page_icon="📋", layout="wide")
st.title("📋 OIT Review Queue")
st.caption(
    "The model sorts. People decide. Nothing on this page auto-approves a request — every "
    "status change below requires an explicit human action."
)

requests = queue_sorted(load_requests())

if not requests:
    st.info("No requests submitted yet. Go to **Submit a Request** to add one.")
    st.stop()

df = pd.DataFrame(requests)

# ---- Summary metrics ----
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Total requests", len(df))
m2.metric("Tier 0 (mandatory)", int((df["tier"] == "Tier 0 — Mandatory Full Review").sum()))
m3.metric("High", int((df["tier"] == "High").sum()))
m4.metric("Medium", int((df["tier"] == "Medium").sum()))
m5.metric("Low", int((df["tier"] == "Low").sum()))

st.divider()

# ---- Filters ----
fc1, fc2, fc3 = st.columns(3)
with fc1:
    agency_filter = st.multiselect("Filter by agency", sorted(df["agency_name"].unique()))
with fc2:
    tier_filter = st.multiselect("Filter by tier", sorted(df["tier"].unique()))
with fc3:
    status_filter = st.multiselect("Filter by status", sorted(df["status"].unique()))

filtered = df.copy()
if agency_filter:
    filtered = filtered[filtered["agency_name"].isin(agency_filter)]
if tier_filter:
    filtered = filtered[filtered["tier"].isin(tier_filter)]
if status_filter:
    filtered = filtered[filtered["status"].isin(status_filter)]

st.markdown(f"### Queue ({len(filtered)} request{'s' if len(filtered) != 1 else ''})")
display_cols = ["request_id", "submitted_at", "agency_name", "product_name", "vendor_name", "tier", "status"]
st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)

st.divider()

# ---- Request detail + human decision ----
st.markdown("### Review a request")
selected_id = st.selectbox("Select a request to review", filtered["request_id"].tolist() if len(filtered) else [])

if selected_id:
    record = next(r for r in requests if r["request_id"] == selected_id)

    dc1, dc2 = st.columns([2, 1])
    with dc1:
        st.markdown(f"#### {record['product_name']} — {record['vendor_name']}")
        st.write(f"**Agency:** {record['agency_name']} ({record['agency_size']})")
        st.write(f"**Category:** {record.get('product_category', '—')}")
        st.write(f"**Data touched:** {', '.join(record.get('data_types_touched', [])) or '—'}")
        st.write(f"**Deployment scope:** {record.get('deployment_scope', '—')}")
        st.write(f"**Vendor testing disclosed:** {record.get('vendor_disclosed_testing', '—')}")
        st.write(f"**Human-in-the-loop planned:** {record.get('human_in_loop_planned', '—')}")
        st.write(f"**Prior vendor incidents:** {record.get('prior_vendor_incidents', '—')}")
        if record.get("vendor_description"):
            with st.expander("Vendor's submitted description"):
                st.write(record["vendor_description"])

        st.markdown(f"**Current tier:** `{record['tier']}`  |  **Status:** `{record['status']}`")

        if record.get("top_factors"):
            st.markdown("**Why this score:**")
            for f in record["top_factors"]:
                st.markdown(f"- {f}")

    with dc2:
        if record.get("probabilities"):
            probs = record["probabilities"]
            fig = px.bar(
                x=list(probs.keys()),
                y=list(probs.values()),
                labels={"x": "Tier", "y": "Model confidence"},
                color=list(probs.keys()),
                color_discrete_map={"Low": "#028090", "Medium": "#E8A33D", "High": "#B7292E"},
            )
            fig.update_layout(showlegend=False, height=280, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Tier 0 requests are rule-routed — no model score exists to display.")

    st.markdown("#### Reviewer decision")
    notes = st.text_area("Notes (optional)", value=record.get("reviewer_notes", ""), key=f"notes_{selected_id}")
    b1, b2, b3, b4 = st.columns(4)
    if b1.button("✅ Approve", key=f"approve_{selected_id}", use_container_width=True):
        update_request_status(selected_id, "Approved", notes)
        st.rerun()
    if b2.button("🚩 Escalate", key=f"escalate_{selected_id}", use_container_width=True):
        update_request_status(selected_id, "Escalated", notes)
        st.rerun()
    if b3.button("❓ Request More Info", key=f"moreinfo_{selected_id}", use_container_width=True):
        update_request_status(selected_id, "More Info Requested", notes)
        st.rerun()
    if b4.button("↩️ Reset to Pending", key=f"reset_{selected_id}", use_container_width=True):
        update_request_status(selected_id, "Pending Review", notes)
        st.rerun()
