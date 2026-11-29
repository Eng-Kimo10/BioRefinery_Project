"""Simplified process model: material balance, published yields and SEC allocation.

The model intentionally does NOT invent steam, reagent, inoculum, cooling-water,
CAPEX, local-price or emission-factor values. Missing details are reported as unavailable.
"""
from __future__ import annotations
from data import Notes, Params

EPS=1e-9
class MassBalanceError(RuntimeError): pass

def _div(a,b,default=None): return a/b if b else default

def _check(checks,cid,ok,value=None,limit=None,fatal=True,note=""):
    checks.append({"id":cid,"ok":bool(ok),"value":value,"limit":limit,"fatal":fatal,"note":note})

def feed_balance(p:Params,ctx:Notes)->dict:
    f=p.feed; m_d=f.F_w*(1-f.x_m); m_W0=f.F_w*f.x_m
    comp={k:v*m_d for k,v in f.w.items()}; other=max(0.0,m_d-sum(comp.values()))
    if other: comp["oth"]=other
    return {"m_d":m_d,"m_W0":m_W0,"w":dict(f.w),"comp":comp}

def oil_block(p:Params,feed:dict,ctx:Notes,checks:list)->dict:
    y=p.yields; m_oil=y.y_oil*p.feed.F_w; pool=feed["comp"].get(y.src_oil,0.0)
    _check(checks,"C2_oil<=pool",m_oil<=pool+EPS,m_oil,pool,True,"source pool is a bookkeeping proxy, not a measured oil composition")
    comp1=dict(feed["comp"]); comp1[y.src_oil]=max(0.0,pool-m_oil)
    m_d1=feed["m_d"]-m_oil; W1=y.rho_w1*feed["m_W0"]
    # Steam demand is not calculated: source-specific steam rate is unavailable.
    ctx.need("process.s_oil",p.process.s_oil)
    return {"m_oil":m_oil,"comp1":comp1,"m_d1":m_d1,"W1":W1,"m1":m_d1+W1,
            "m_stm":None,"closure":None}

def pectin_block(p:Params,feed:dict,oil:dict,ctx:Notes,checks:list)->dict:
    y,pr=p.yields,p.process
    pec_dry=y.y_pec_d*feed["m_d"]; pec_avail=oil["comp1"].get("pec",0.0)
    _check(checks,"C3_pectin<=available",pec_dry<=pec_avail+EPS,pec_dry,pec_avail,True)
    m_pec=pec_dry/(1-y.x_prod)
    leach={k:lam*oil["comp1"].get(k,0.0) for k,lam in y.leach.items()}
    comp2=dict(oil["comp1"])
    for k,v in leach.items(): comp2[k]=max(0.0,comp2.get(k,0.0)-v)
    comp2["pec"]=max(0.0,pec_avail-pec_dry)
    res_d=sum(comp2.values()); res_w=res_d/y.TS_res; W_res=res_w-res_d
    W_add=pr.r_LS*oil["m1"]
    # No unsupported reagent recipe or ethanol-recovery assumption.
    for key in ("process.c_CA","process.eta_E","process.r_w"):
        ctx.need(key,None)
    m_CA=m_SHMP=m_EtOH_mu=R_tot=None
    slur=oil["m1"]+W_add
    hyd=slur-res_w; W_hyd=oil["W1"]+W_add-W_res
    ww=hyd-m_pec
    _check(checks,"C8a_hydrolysate_water>=0",W_hyd>=-EPS,W_hyd,0,True)
    _check(checks,"C8b_hydrolysate>=0",hyd>=-EPS,hyd,0,True)
    _check(checks,"C8c_wastewater>=0",ww>=-EPS,ww,0,True,"simplified liquid balance; reagents/ethanol excluded")
    solids_closure=feed["m_d"]-(oil["m_oil"]+pec_dry+sum(leach.values())+res_d)
    return {"pec_dry":pec_dry,"m_pec":m_pec,"leach":leach,"comp2":comp2,"res_d":res_d,"res_w":res_w,
            "W_res":W_res,"W_add":W_add,"m_CA":m_CA,"m_SHMP":m_SHMP,"m_EtOH_mu":m_EtOH_mu,"R_tot":R_tot,
            "slur":slur,"hyd":hyd,"W_hyd":W_hyd,"ww":ww,"ethanol":None,
            "ww_identity":None,"solids_closure":solids_closure}

def biogas_block(p:Params,feed:dict,pec:dict,ctx:Notes,checks:list)->dict:
    y,e=p.yields,p.energy; res_d=pec["res_d"]
    VS_V1=y.f_VS*res_d; VS_V2=res_d-pec["comp2"].get("ash",0.0)
    m_VS=VS_V1 if y.vs_mode=="V1" else VS_V2
    V_bg=y.B_VS*m_VS; V_CH4=y.y_CH4*V_bg; V_CO2=(1-y.y_CH4)*V_bg
    rho_bg=(y.y_CH4*e.M_CH4+(1-y.y_CH4)*e.M_CO2)/e.V_m; m_bg=rho_bg*V_bg
    for key in ("process.f_VS_inoc","process.c_nut","process.W_dil"): ctx.need(key,None)
    dig_in=pec["res_w"] # excludes unquantified inoculum/nutrients/dilution water
    m_dig=dig_in-m_bg
    _check(checks,"C6_VS<=residue",0<=m_VS<=res_d+EPS,m_VS,res_d,True)
    _check(checks,"C_digestate>=0",m_dig>=-EPS,m_dig,0,False,"indicative only; AD additions and water balance excluded")
    return {"m_VS":m_VS,"VS_V1":VS_V1,"VS_V2":VS_V2,"V_bg":V_bg,"V_CH4":V_CH4,"V_CO2":V_CO2,
            "rho_bg":rho_bg,"m_bg":m_bg,"m_inoc":None,"m_nut":None,"W_dil":None,"dig_in":dig_in,
            "m_dig":m_dig,"dig_solids":None,"C_bg":(V_bg/e.V_m)*e.M_C,"CCE":None}

def energy_balance(p:Params,oil:dict,pec:dict,bio:dict,ctx:Notes)->dict:
    e=p.energy; Q_sec=e.SEC*p.feed.F_w
    Q_k={k:e.phi[k]*Q_sec for k in ("OIL","PEC","BIO")}
    E_bg=bio["V_CH4"]*e.LHV_CH4
    V_sold=(1-e.f_int)*bio["V_bg"]
    return {"Q_sec":Q_sec,"Q_k":Q_k,"Q_tot":Q_sec,"Q_th_k":None,"W_k":None,
            "Q_th_tot":None,"W_tot":None,"kW_tot":Q_sec/3.6,"steam_k":None,"E_bg":E_bg,
            "E_int":None,"E_int_th":None,"E_int_el":None,"Q_th_net":None,"W_el_net":None,
            "SGI":None,"V_sold":V_sold,"m_bg_sold":(1-e.f_int)*bio["m_bg"],"Q_fuel":None,
            "m_steam_net":None,"Q_cool":None,"V_cw":None,"V_pw":None,"bottom_up":None,"rho_E":None}

def run_model(p:Params,strict:bool=True)->dict:
    p.validate(); ctx=Notes(); checks=[]
    ctx.warn("Simplified model: steam, reagent doses, ethanol recovery, inoculum/nutrients, and full utility streams are not calculated.")
    ctx.warn("Oil is deducted from the fat component only as a bookkeeping proxy; the source does not establish this component mapping.")
    ctx.warn("Pectin yield is derived from S1 Table 7 simulation yield (22.75 kg/t wet OPW), not the ambiguous experimental 10.35% value.")
    feed=feed_balance(p,ctx); oil=oil_block(p,feed,ctx,checks); pec=pectin_block(p,feed,oil,ctx,checks)
    bio=biogas_block(p,feed,pec,ctx,checks); en=energy_balance(p,oil,pec,bio,ctx)
    F=p.feed.F_w; H=p.feed.H_op*p.feed.CF
    yields={"oil_kg_per_t":1000*_div(oil["m_oil"],F),"pectin_kg_per_t_wet":1000*_div(pec["m_pec"],F),
            "biogas_Nm3_per_t":1000*_div(bio["V_bg"],F),"CH4_Nm3_per_t":1000*_div(bio["V_CH4"],F),
            "R_pec":_div(pec["pec_dry"],oil["comp1"].get("pec")),"R_oil_fat":_div(oil["m_oil"],feed["comp"].get("fat")),
            "Y_res":_div(pec["res_d"],feed["m_d"]),"Y_tot":None}
    annual={"H_y":H,"oil_kg_y":oil["m_oil"]*H,"pectin_kg_y":pec["m_pec"]*H,
            "biogas_Nm3_y":bio["V_bg"]*H,"biogas_sold_Nm3_y":en["V_sold"]*H,
            "biogas_sold_kg_y":en["m_bg_sold"]*H,"digestate_kg_y":None,"feed_t_y":F*H/1000}
    inputs={"F_w":F,"steam":None,"water_add":pec["W_add"],"citric_acid":None,"SHMP":None,
            "ethanol_makeup":None,"inoculum":None,"nutrients":None,"dilution_water":None}
    outputs={"oil":oil["m_oil"],"pectin":pec["m_pec"],"biogas":bio["m_bg"],"wastewater_pectin":pec["ww"],"digestate":None}
    reagents={"citric_acid":None,"SHMP":None,"ethanol_makeup":None,"nutrients":None,"R_tot":None}
    utilities={"steam_kg_h":None,"electricity_MJ_h":None,"cooling_water_m3_h":None,"process_water_m3_h":None,"fuel_MJ_h":None}
    failed=[c for c in checks if not c["ok"] and c["fatal"]]
    closure=None # full plant closure unavailable because several streams are intentionally unquantified
    res={"feed":feed,"oil":oil,"pectin":pec,"biogas":bio,"energy":en,"inputs":inputs,"outputs":outputs,
         "closure":closure,"yields":yields,"annual":annual,"H_y":H,"reagents":reagents,"utilities":utilities,
         "checks":checks,"warnings":ctx.warnings,"missing":ctx.missing,"ctx":ctx}
    if failed and strict: raise MassBalanceError("; ".join(c["id"] for c in failed))
    return res

def run_all(p:Params,strict:bool=True)->dict:
    import economics,emissions
    res=run_model(p,strict); res["econ"]=economics.run_economics(p,res); res["emissions"]=emissions.run_emissions(p,res)
    return res

def mpsef(p:Params,lo:float,hi:float):
    """Retained legacy function name; NPV is not calculated in the simplified model."""
    return None
