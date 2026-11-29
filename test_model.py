"""Regression tests for the simplified, evidence-led OPW model."""
import math
from data import preset_s1, ValidationError
from model import run_model, run_all, MassBalanceError

def test_feed_balance():
    r=run_model(preset_s1()); assert math.isclose(r["feed"]["m_d"],60.116,rel_tol=1e-6)
    assert math.isclose(r["feed"]["m_W0"],219.884,rel_tol=1e-6)

def test_reference_oil_pectin_yields():
    r=run_model(preset_s1())
    assert math.isclose(r["yields"]["oil_kg_per_t"],6.07,rel_tol=1e-9)
    assert math.isclose(r["yields"]["pectin_kg_per_t_wet"],22.75,rel_tol=1e-3)

def test_energy_reference_split():
    r=run_model(preset_s1()); q=r["energy"]
    assert math.isclose(q["Q_sec"],820.4,rel_tol=1e-9)
    assert math.isclose(q["Q_k"]["OIL"],418.404,rel_tol=1e-3)
    assert math.isclose(q["Q_k"]["PEC"],295.344,rel_tol=1e-3)
    assert math.isclose(q["Q_k"]["BIO"],106.652,rel_tol=1e-3)

def test_missing_streams_are_none_not_zero():
    r=run_model(preset_s1())
    assert r["oil"]["m_stm"] is None
    assert r["reagents"]["citric_acid"] is None
    assert r["utilities"]["electricity_MJ_h"] is None

def test_no_fabricated_economics_or_emissions():
    r=run_all(preset_s1())
    assert r["econ"]["NPV"] is None and r["econ"]["IRR"] is None
    assert r["emissions"]["E_op"] is None and not r["emissions"]["calculated"]

def test_invalid_input_rejected():
    try: preset_s1().update({"feed.x_m":1.0})
    except ValidationError: return
    assert False, "invalid moisture should be rejected"

if __name__=="__main__":
    import pytest; raise SystemExit(pytest.main([__file__]))
