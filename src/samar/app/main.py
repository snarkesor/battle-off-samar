"""
Battle off Samar — Historical Research Workbench.

Streamlit application skeleton.
Milestone 5 will build out the full interactive map and timeline.
"""

import streamlit as st

st.set_page_config(
    page_title="Battle off Samar — Historical Reconstruction",
    page_icon="⚓",
    layout="wide",
)

st.title("⚓ Battle off Samar")
st.caption("October 25, 1944 — Historical Reconstruction System")

st.info(
    "Application skeleton — database connection and visualization coming in Milestones 2–5.",
    icon="🔬",
)

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Vessels registered", "—")
with col2:
    st.metric("Observations approved", "—")
with col3:
    st.metric("Reconstruction runs", "—")

st.divider()
st.markdown(
    """
**What this will be:**
- Interactive geographic map of vessel positions over time
- Time slider covering the engagement (c. 0645–0920 local, October 25, 1944)
- Vessel inspection: documented positions, reconstructed tracks, source documents
- Clear distinction between documented facts and derived inferences
- Direct links from any position or event to the underlying source passage

*Historical evidence first. Reconstruction second. Visualization third. Cinema last.*
"""
)
