"""Preliminary economics only. No NPV/IRR/CAPEX is calculated without sourced inputs."""
from data import Params

def annuity_factor(i,n):
    return float(n) if i==0 else (1-(1+i)**(-n))/i

def ramp_factor(ramp,t): return ramp[t-1] if t<=len(ramp) else 1.0

def revenue_rate(p:Params,res:dict)->dict:
    ec=p.econ; out={"oil":None,"pectin":None,"biogas":None,"digestate":None,"disposal_fee":None,"total":None}
    pairs={"oil":(res["oil"]["m_oil"],ec.P_oil),"pectin":(res["pectin"]["m_pec"],ec.P_pec),
           "biogas":(res["energy"]["m_bg_sold"],ec.P_bg)}
    for k,(flow,price) in pairs.items(): out[k]=flow*price if price is not None else None
    if all(out[k] is not None for k in ("oil","pectin","biogas")): out["total"]=sum(out[k] for k in ("oil","pectin","biogas"))
    return out

def variable_cost_rate(p:Params,res:dict,ctx=None)->dict:
    # Reagent and utility rates are intentionally not estimated from missing process data.
    return {"raw_material":None,"reagents":None,"reagent_detail":None,"utilities":None,"utility_detail":None,"total":None}

def capex(p:Params,res:dict,ctx=None)->dict:
    return {"C_eq_k":None,"C_eq":None,"FCI":None,"FCI_startup":None,"complete":False}

def run_economics(p:Params,res:dict)->dict:
    rev=revenue_rate(p,res); H=res["H_y"]
    annual_revenue=rev["total"]*H if rev["total"] is not None else None
    return {"revenue_rate_USD_h":rev,"revenue_full_USD_y":annual_revenue,
            "variable_cost_rate_USD_h":variable_cost_rate(p,res),"variable_cost_full_USD_y":None,
            "fixed_cost_USD_y":None,"capex":capex(p,res),"C_inv":None,"D_annual":None,
            "NPV":None,"NPM":None,"gross_margin":None,"ROI":None,"PBP":None,
            "PBP_discounted":None,"IRR":None,"capex_complete":False,"provisional":True,
            "provisional_reasons":["Egypt-specific product/feedstock prices unavailable","reagent and utility consumption incomplete",
                                    "equipment CAPEX and fixed operating costs unavailable"],
            "note":"Preliminary sales potential only; this is not a profitability or investment-feasibility result."}

# Legacy helpers retained for compatibility with existing notebooks/scripts.
def npv_from_flows(cf,i,c_inv,rec_n=0.0): return None
def payback(cf,c_inv,i=None): return None
def irr(cf,c_inv,rec_n=0.0): return None
