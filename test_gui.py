"""Integration and regression tests for the OPW Biorefinery GUI, exports, and model bridge."""
from __future__ import annotations

import hashlib
import math
from io import BytesIO
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

import data
import model
from gui.exports import build_excel_report, build_word_report
from gui.pages_docs import EQUATION_GROUPS, SOURCE_FILES
from gui.pfd import STAGES, render_detailed_pfd_svg, stage_inspector_data
from gui.state import (
    EDITABLE_SPECS,
    REFERENCE_CONDITIONS,
    compute_sensitivity_tables,
    fmt_val,
)

ROOT = Path(__file__).resolve().parent
PRESERVED_VERBATIM_FILES = (
    "data.py",
    "economics.py",
    "emissions.py",
    "validation_report.py",
    "test_model.py",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_core_files_preserved_and_condensate_removed():
    backup_dir = ROOT / "_original_backup"
    for fname in PRESERVED_VERBATIM_FILES:
        assert (ROOT / fname).exists(), f"Missing {fname} in project root"
        assert _sha256(ROOT / fname) == _sha256(backup_dir / fname), f"{fname} was modified!"

    # Condensate tracking completely removed from model output and PFD/GUI
    res = model.run_model(data.preset_s1(), strict=True)
    assert "m_cond" not in res["oil"]
    pfd_svg = render_detailed_pfd_svg("Essential Oil Extraction", data.preset_s1(), res)
    assert "m_cond" not in pfd_svg and "Condensate" not in pfd_svg
    assert "None" not in pfd_svg and "Unavailable" not in pfd_svg
    # Lightweight CSS/SVG flow animation present & Overall Plant Mass Closure removed from PFD inspector
    assert "opwFlowDash" in pfd_svg and "animateMotion" in pfd_svg
    overall_info = stage_inspector_data("Overall Biorefinery", data.preset_s1(), res)
    assert not any("mass closure" in row["Condition"].lower() for row in overall_info["Conditions"])


def test_missing_value_formatting_never_zero():
    assert fmt_val(None) == "Unavailable (None)"
    assert fmt_val(None, "USD/y") == "Unavailable (None)"
    assert fmt_val(0.0, "kg/h", 2) == "0.00 kg/h"


def test_non_active_parameters_moved_to_reference_conditions():
    editable_paths = {spec.path for specs in EDITABLE_SPECS.values() for spec in specs}
    for non_active in ("process.T_dist", "process.T_hyd", "process.T_dig", "process.IS", "yields.src_oil"):
        assert non_active not in editable_paths
    ref_vars = {row["Variable"] for row in REFERENCE_CONDITIONS}
    for non_active in ("process.T_dist", "process.T_hyd", "process.T_dig", "process.IS", "yields.src_oil"):
        assert non_active in ref_vars


def test_default_model_benchmarks_and_annual_scaling():
    p = data.preset_s1()
    direct = model.run_all(p, strict=True)
    assert math.isclose(direct["oil"]["m_oil"], 1.6996, abs_tol=1e-4)
    assert math.isclose(direct["pectin"]["m_pec"], 6.3699, abs_tol=5e-4)
    assert math.isclose(direct["biogas"]["V_bg"], 20.0074, abs_tol=5e-4)
    assert math.isclose(direct["biogas"]["V_CH4"], 13.3509, abs_tol=5e-4)
    assert math.isclose(direct["energy"]["Q_sec"], 820.4, rel_tol=1e-9)
    assert math.isclose(direct["pectin"]["W_add"], 5566.008, abs_tol=1.0)
    assert math.isclose(p.process.IS * direct["biogas"]["m_VS"], 11.9147, abs_tol=1e-2)
    assert direct["outputs"]["digestate"] is None
    assert direct["closure"] is None
    assert direct["econ"]["NPV"] is None

    # Annual results respond to H_op and CF without changing hourly values
    p_half = p.update({"feed.H_op": 4000.0, "feed.CF": 0.5})
    r_half = model.run_model(p_half, strict=True)
    assert math.isclose(r_half["H_y"], 2000.0, rel_tol=1e-9)
    assert math.isclose(r_half["oil"]["m_oil"], direct["oil"]["m_oil"], rel_tol=1e-9)
    assert math.isclose(r_half["annual"]["oil_kg_y"], direct["oil"]["m_oil"] * 2000.0, rel_tol=1e-9)
    assert math.isclose(r_half["annual"]["feed_t_y"], 280.0 * 2000.0 / 1000.0, rel_tol=1e-9)

    for stage in STAGES:
        info = stage_inspector_data(stage, p, direct)
        assert "Inputs" in info and "Outputs" in info and "Conditions" in info


def test_feed_flow_scaling_and_sensitivity_use_model():
    p_base = data.preset_s1()
    r_base = model.run_all(p_base, strict=True)

    p_double = p_base.update({"feed.F_w": 560.0})
    r_double = model.run_all(p_double, strict=True)

    assert math.isclose(r_double["oil"]["m_oil"], 2.0 * r_base["oil"]["m_oil"], rel_tol=1e-9)
    assert math.isclose(r_double["pectin"]["m_pec"], 2.0 * r_base["pectin"]["m_pec"], rel_tol=1e-9)
    assert math.isclose(r_double["biogas"]["V_bg"], 2.0 * r_base["biogas"]["V_bg"], rel_tol=1e-9)
    assert math.isclose(r_double["biogas"]["V_CH4"], 2.0 * r_base["biogas"]["V_CH4"], rel_tol=1e-9)
    assert math.isclose(r_double["energy"]["Q_sec"], 2.0 * r_base["energy"]["Q_sec"], rel_tol=1e-9)

    leach_rows, rho_rows = compute_sensitivity_tables(p_base)
    assert [r["leach.ext (-)"] for r in leach_rows] == [0.0, 0.5, 1.0]
    assert leach_rows[0]["Biogas Rate (Nm3/h)"] > leach_rows[2]["Biogas Rate (Nm3/h)"]
    assert [r["rho_w1 (-)"] for r in rho_rows] == [0.0, 0.5, 1.0]
    assert rho_rows[0]["Pectin Water W_add (kg/h)"] < rho_rows[2]["Pectin Water W_add (kg/h)"]


def test_invalid_inputs_and_mass_balance_errors():
    p = data.preset_s1()
    for bad in ({"feed.F_w": -5.0}, {"feed.x_m": 1.0}, {"energy.phi.OIL": 0.9}, {"feed.w.cel": 0.9}):
        try:
            p.update(bad)
            assert False, f"Expected ValidationError for {bad}"
        except data.ValidationError:
            pass

    p_over_oil = p.update({"yields.y_oil": 0.05})
    try:
        model.run_model(p_over_oil, strict=True)
        assert False, "Expected MassBalanceError when y_oil exceeds proxy fat pool"
    except model.MassBalanceError:
        pass


def test_excel_and_word_exports_reflect_dynamic_state():
    # Default state export
    p0 = data.preset_s1()
    r0 = model.run_all(p0, strict=True)
    xlsx0 = build_excel_report(p0, r0)
    wb0 = load_workbook(BytesIO(xlsx0))
    assert wb0.sheetnames == ["Inputs", "Simulation Results", "Annual Production", "Energy & Economics"]

    # Updated state export (feed doubled + user prices entered)
    p1 = p0.update({"feed.F_w": 560.0, "feed.CF": 0.5, "econ.P_oil": 12.0, "econ.P_pec": 14.0, "econ.P_bg": 0.30})
    r1 = model.run_all(p1, strict=True)
    meta = {
        "P_oil": {"source": "Test Source", "year": "2026"},
        "P_pec": {"source": "Test Source", "year": "2026"},
        "P_bg": {"source": "Test Source", "year": "2026"},
    }
    xlsx1 = build_excel_report(p1, r1, meta)
    wb1 = load_workbook(BytesIO(xlsx1))
    sim_rows = {row[2]: row[3] for row in wb1["Simulation Results"].iter_rows(min_row=5, values_only=True)}
    ann_rows = {row[2]: row[3] for row in wb1["Annual Production"].iter_rows(min_row=5, values_only=True)}
    ee_rows = {row[2]: row[3] for row in wb1["Energy & Economics"].iter_rows(min_row=5, values_only=True)}
    assert math.isclose(sim_rows["m_oil"], r1["oil"]["m_oil"], rel_tol=1e-9)
    assert math.isclose(ann_rows["H_effective"], 3960.0, rel_tol=1e-9)
    assert "digestate_kg_y" not in ann_rows
    assert ee_rows["revenue_full_USD_y"] is not None and math.isclose(ee_rows["revenue_full_USD_y"], r1["econ"]["revenue_full_USD_y"], rel_tol=1e-6)

    # Word report reflects updated feed & 10 sections
    docx1 = build_word_report(p1, r1, meta)
    doc = Document(BytesIO(docx1))
    full_text = "\n".join(par.text for par in doc.paragraphs)
    assert "560.00 kg/h" in full_text
    assert "3,960" in full_text
    for sec_num in ("1. Project Overview", "5. Essential Oil", "7. Energy Analysis", "10. Conclusion"):
        assert sec_num in full_text


def test_docs_registry_valid():
    assert len(EQUATION_GROUPS) == 5
    for rel_path in SOURCE_FILES.values():
        assert (ROOT / rel_path).exists()
        assert not any(bad in rel_path for bad in (".venv", "__pycache__", "_original_backup", ".streamlit"))


def test_streamlit_app_all_pages_render_cleanly():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception, f"Overview page raised: {at.exception}"

    # Verify Model Scope section removed & download buttons present on Overview
    assert not any("Model Scope & Unquantified Streams" in m.value for m in at.markdown)

    nav_options = list(at.sidebar.radio[0].options)
    assert not any("Environmental" in opt or "Reference Benchmark" in opt for opt in nav_options)

    expected_pages = [
        "1. Overview Dashboard",
        "2. Process Flow Diagram",
        "3. Process Inputs",
        "4. Process Simulation",
        "5. Energy Analysis",
        "6. Preliminary Economic Assessment",
        "7. Mathematical Model",
        "8. Python Code",
    ]
    assert nav_options == expected_pages
    for page in expected_pages:
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, f"Page '{page}' raised: {at.exception}"

    # Verify f_int updates Exported Methane Energy on Energy Analysis
    at.sidebar.radio[0].set_value("3. Process Inputs").run()
    assert not at.exception
    fint_input = [w for w in at.number_input if w.key and w.key.startswith("inp_energy.f_int_")][0]
    fint_input.set_value(0.25).run()
    apply_run_btn = [b for b in at.button if "Apply & Run Simulation" in b.label][0]
    apply_run_btn.click().run()
    assert not at.exception

    at.sidebar.radio[0].set_value("5. Energy Analysis").run()
    assert not at.exception
    info_text = " ".join(i.value for i in at.info)
    assert "358.47 MJ/h" in info_text and "477.96 MJ/h" in info_text

    # Reset back to S1 defaults
    at.sidebar.radio[0].set_value("3. Process Inputs").run()
    reset_btn = [b for b in at.button if "Reset to S1 Defaults" in b.label][0]
    reset_btn.click().run()
    assert not at.exception
    fw_input_after = [w for w in at.number_input if w.key and w.key.startswith("inp_feed.F_w_")][0]
    assert fw_input_after.value == 280.0
