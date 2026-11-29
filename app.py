"""Main Streamlit application for the Orange Peel Waste (OPW) Integrated Biorefinery."""
from __future__ import annotations

import streamlit as st

from gui.pages_analysis import render_economics_page, render_energy_page
from gui.pages_docs import render_math_model_page, render_python_code_page
from gui.pages_overview import render_overview_page, render_pfd_page
from gui.pages_process import render_inputs_page, render_simulation_page
from gui.state import init_state, params_dirty
from gui.theme import inject_css

PAGES = {
    "1. Overview Dashboard": render_overview_page,
    "2. Process Flow Diagram": render_pfd_page,
    "3. Process Inputs": render_inputs_page,
    "4. Process Simulation": render_simulation_page,
    "5. Energy Analysis": render_energy_page,
    "6. Preliminary Economic Assessment": render_economics_page,
    "7. Mathematical Model": render_math_model_page,
    "8. Python Code": render_python_code_page,
}


def main() -> None:
    st.set_page_config(
        page_title="OPW Integrated Biorefinery Simulation",
        page_icon="🍊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_css()
    init_state()

    with st.sidebar:
        st.markdown("### OPW Biorefinery Simulator")
        st.caption("Undergraduate ChemEng Project\nPrimary Reference: S1 (Ortiz-Sanchez et al., 2021)")
        st.markdown("---")
        selected_page = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")
        st.markdown("---")

    PAGES[selected_page]()

    with st.sidebar:
        p = st.session_state["params"]
        res = st.session_state["sim_results"]
        st.markdown("**Active Case Snapshot**")
        st.markdown(
            f"- Feed: **{p.feed.F_w:,.1f} kg/h** wet\n"
            f"- Oil: **{res['oil']['m_oil']:,.3f} kg/h**\n"
            f"- Pectin: **{res['pectin']['m_pec']:,.3f} kg/h**\n"
            f"- Biogas: **{res['biogas']['V_bg']:,.3f} Nm3/h**\n"
            f"- SEC: **{p.energy.SEC:,.2f} MJ/kg**\n"
            f"- Hours: **{res['H_y']:,.0f} h/y**"
        )
        if params_dirty():
            st.warning("Inputs modified — run simulation to update.")
        st.markdown("---")
        st.caption("Data Tags: [P] Published | [D] Derived | [A] Assumption | [K] Constant")


if __name__ == "__main__":
    main()
