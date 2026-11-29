"""Emissions module intentionally reports NOT CALCULATED until complete factors exist."""
def run_emissions(p,res):
    return {"E_el":None,"E_th":None,"E_reag":None,"E_slip":None,"E_dig_ww":None,
            "E_biogenic":None,"E_op":None,"E_cred":None,"E_net":None,"E_base":None,
            "delta_E":None,"reduction_fraction":None,"intensity_kg_per_kg_OPW":None,
            "delta_E_t_y":None,"baseline_unverified":True,"calculated":False,
            "missing_inputs":["electricity/fuel/reagent emission factors","methane leakage and GWP",
                              "wastewater/digestate factors","validated Egypt waste-management baseline"]}
