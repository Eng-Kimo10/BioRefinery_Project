"""Editable inputs for the orange-peel-waste biorefinery (oil -> pectin -> biogas).

Keep the original Claude variable names to make future extensions easy.
Tags: [P] published in S1; [D] derived from S1; [A] explicit modelling assumption;
[K] physical constant. None means unavailable/not modelled, never a measured zero.
Primary source S1: Ortiz-Sanchez et al. (2021), DOI: 10.1007/s13399-020-00627-y.
"""
from __future__ import annotations
import copy
from dataclasses import dataclass, field
from typing import Dict, Optional

COMPONENTS = ("ext", "cel", "hem", "lig", "pec", "pro", "fat", "ash")
TOL = 1e-3

class ValidationError(ValueError):
    pass

class Notes:
    def __init__(self):
        self.warnings = []
        self.missing = []
    def warn(self, msg):
        if msg not in self.warnings: self.warnings.append(msg)
    def need(self, name, value, default=None):
        if value is None:
            if name not in self.missing: self.missing.append(name)
            return default
        return value

@dataclass
class Feed:
    F_w: float = 280.0                 # kg/h wet [P] S1 p.654
    x_m: float = 0.7853                # kg water/kg wet OPW [P] S1 Table 4
    w: Dict[str,float] = field(default_factory=lambda: {
        "ext":0.3055,"cel":0.3017,"hem":0.0935,"lig":0.0507,
        "pec":0.1118,"pro":0.0486,"fat":0.0518,"ash":0.0361}) # kg/kg dry [P]
    H_op: float = 7920.0               # h/y [A] 330 operating days x 24 h
    CF: float = 1.0                    # [A]

@dataclass
class Yields:
    y_oil: float = 0.00607             # kg/kg wet [P] S1 Table 7 (simulation)
    src_oil: str = "fat"               # bookkeeping proxy only [A], not a proven chemical pool
    y_pec_d: float = 0.10596           # kg/kg dry feed [D] from 22.75 kg/t wet / (1-x_m)
    x_prod: float = 0.0                # product moisture fraction [A], dry product basis
    leach: Dict[str,float] = field(default_factory=lambda: {"ext":1.0}) # [A] simplified extraction assumption
    rho_w1: float = 1.0                # fraction of feed water retained [A]
    TS_res: float = 0.1505             # kg total solids/kg wet residue [P] S1 3.1.4
    f_VS: float = 0.8844               # VS/TS = 13.31/15.05 [D] S1 3.1.4
    vs_mode: str = "V1"                # measured VS/TS route
    B_VS: float = 0.67167              # Nm3 biogas/kg VS [P] S1 experimental
    y_CH4: float = 0.6673              # Nm3 CH4/Nm3 biogas [P] S1 experimental
    w_C_res: Optional[float] = None    # not required in simplified model

@dataclass
class Process:
    T_dist: float = 363.15             # K, 90 C [P] S1
    T_hyd: float = 353.15              # K, 80 C [P] S1
    T_dig: float = 310.15              # K, 37 C [P] S1
    T_0: float = 298.15                # K [K]
    s_oil: Optional[float] = None      # kg steam/kg wet feed; not published clearly
    r_LS: float = 20.0                 # kg water/kg wet solid [P] S1 2.1.5
    c_CA: Optional[float] = None       # excluded: exact dose not established
    c_SHMP: float = 0.007              # mass fraction [P] S1; basis requires confirmation
    r_E: float = 2.0                  # L ethanol/L hydrolysate [P] simulation
    x_E: float = 0.95                 # ethanol volume fraction [P] simulation
    r_w: Optional[float] = None       # wash ratio unavailable
    eta_E: Optional[float] = None     # ethanol recovery unavailable
    rho_EtOH: float = 789.0           # kg/m3 [K]
    rho_hyd: float = 1000.0           # kg/m3 [A]
    DF: float = 0.3927                # retained for traceability; not used
    R_col: float = 1.26               # retained for traceability; not used
    RME: float = 0.0986               # reported RME; NOT used to infer reagent recipe
    mode_R: str = "SIMPLIFIED"       # no unsupported reagent allocation
    a_r: Optional[Dict[str,float]] = None
    IS: float = 0.4                   # kg inoculum VS/kg substrate VS [P] S1
    f_VS_inoc: Optional[float] = None # excluded; inoculum mass not calculated
    c_nut: Optional[float] = None     # excluded
    W_dil: Optional[float] = None     # excluded

@dataclass
class Energy:
    SEC: float = 2.93                 # MJ/kg wet OPW [P] S1 Table 8
    phi: Dict[str,float] = field(default_factory=lambda:{"OIL":0.51,"PEC":0.36,"BIO":0.13}) # [P] S1
    psi_el: Optional[float] = None    # unknown thermal/electric split; do not assume 0
    eta_HR: Optional[float] = None    # excluded
    eta_boil: Optional[float] = None # excluded
    dT_cw: Optional[float] = None    # excluded
    f_rec_w: Optional[float] = None  # excluded
    f_int: float = 0.0                # no internal gas use assumed in base case [A]
    eta_conv: Optional[float] = None # not needed for SEC report
    energy_mode: str = "E2"           # published SEC top-down
    lam_stm: float = 2.257            # MJ/kg [K]
    cp_w: float = 0.00418             # MJ/(kg K) [K]
    rho_w: float = 1000.0             # kg/m3 [K]
    T_sat: float = 373.15             # K [K]
    V_m: float = 22.414               # Nm3/kmol [K]
    M_CH4: float = 16.043             # kg/kmol [K]
    M_CO2: float = 44.010             # kg/kmol [K]
    M_C: float = 12.011               # kg/kmol [K]
    LHV_CH4: float = 35.8             # MJ/Nm3 [K]

@dataclass
class Economics:
    # Prices are intentionally blank until an Egypt-specific source is selected.
    p_OPW: Optional[float] = None
    p_CA: Optional[float] = None
    p_EtOH: Optional[float] = None
    p_w: Optional[float] = None
    p_el: Optional[float] = None
    p_cw: Optional[float] = None
    p_stm: Optional[float] = None
    P_oil: Optional[float] = None
    P_pec: Optional[float] = None
    P_bg: Optional[float] = None
    p_SHMP: Optional[float] = None
    p_nut: Optional[float] = None
    P_dig: Optional[float] = None
    p_disp: Optional[float] = None
    i: Optional[float] = None
    phi_tax: Optional[float] = None
    n: Optional[int] = None
    n_dep: Optional[int] = None
    w_op: Optional[float] = None
    N_op: Optional[float] = None
    m_L: float = 0.0
    F_ref_labor: float = 280.0
    C_ref: Dict[str,Optional[float]] = field(default_factory=lambda:{"OIL":None,"PEC":None,"BIO":None})
    Phi_ref: Dict[str,Optional[float]] = field(default_factory=lambda:{"OIL":None,"PEC":None,"BIO":None})
    n_sc: float = 0.6                  # [P] S2 Eq.10, methodology only
    f_idx: float = 1.0
    f_inst: Optional[float] = None
    f_su: Optional[float] = None
    C_land: Optional[float] = None
    f_WC: Optional[float] = None
    f_salv: Optional[float] = None
    f_m: Optional[float] = None
    f_oh: Optional[float] = None
    f_fg: Optional[float] = None
    ramp: tuple = (1.0,)
    tax_mode: str = "floor0"
    cf_form: str = "standard"

@dataclass
class Environment:
    EF_el: Optional[float] = None
    EF_fuel: Optional[float] = None
    EF_r: Dict[str,Optional[float]] = field(default_factory=lambda:{"CA":None,"EtOH":None,"SHMP":None,"nut":None})
    f_slip: Optional[float] = None
    GWP_CH4: Optional[float] = None
    EF_dig: Optional[float] = None
    EF_ww: Optional[float] = None
    EF_base: Dict[str,Optional[float]] = field(default_factory=lambda:{"landfill":None})
    alpha: Dict[str,float] = field(default_factory=lambda:{"landfill":1.0})
    EF_NG: Optional[float] = None
    EF_disp: Dict[str,Optional[float]] = field(default_factory=lambda:{"oil":None,"pec":None})
    bio_toggle: bool = False

@dataclass
class Params:
    feed: Feed = field(default_factory=Feed)
    yields: Yields = field(default_factory=Yields)
    process: Process = field(default_factory=Process)
    energy: Energy = field(default_factory=Energy)
    econ: Economics = field(default_factory=Economics)
    env: Environment = field(default_factory=Environment)
    def update(self, changes):
        new=copy.deepcopy(self)
        for path,val in changes.items():
            obj=new
            parts=path.split('.')
            for part in parts[:-1]: obj=obj[part] if isinstance(obj,dict) else getattr(obj,part)
            if isinstance(obj,dict): obj[parts[-1]]=val
            elif hasattr(obj,parts[-1]): setattr(obj,parts[-1],val)
            else: raise KeyError(f"Unknown parameter path: {path}")
        new.validate(); return new
    def validate(self):
        f,y,pr,e=self.feed,self.yields,self.process,self.energy
        if f.F_w<0 or not 0<=f.x_m<1: raise ValidationError("Invalid feed flow or moisture fraction")
        if not 0<=f.H_op<=8760 or not 0<=f.CF<=1: raise ValidationError("Invalid annual operating hours/capacity factor")
        if any(v<0 for v in f.w.values()) or sum(f.w.values())>1+TOL: raise ValidationError("Invalid dry-feed composition")
        if y.src_oil not in COMPONENTS or not 0<=y.y_oil<=1 or not 0<=y.y_pec_d<=1: raise ValidationError("Invalid product yield/source")
        if not 0<=y.x_prod<1 or not 0<y.TS_res<=1 or not 0<y.f_VS<=1 or y.B_VS<0 or not 0<=y.y_CH4<=1: raise ValidationError("Invalid residue/biogas parameters")
        if any(k not in COMPONENTS or not 0<=v<=1 for k,v in y.leach.items()): raise ValidationError("Invalid leaching fractions")
        if pr.r_LS<0 or pr.mode_R!="SIMPLIFIED": raise ValidationError("Use SIMPLIFIED reagent mode in this version")
        if not 0<=e.SEC or set(e.phi)!={"OIL","PEC","BIO"} or any(v<0 for v in e.phi.values()) or abs(sum(e.phi.values())-1)>TOL: raise ValidationError("Invalid SEC allocation")
        if not 0<=e.f_int<=1: raise ValidationError("Invalid internal biogas fraction")
        return None

def preset_s1():
    """S1 technical reference case; Colombian economic prices are deliberately not imported."""
    p=Params(); p.validate(); return p

def preset_s2_economics():
    """Legacy name retained for compatibility; S2 economics are not populated into this OPW case."""
    return preset_s1()
