"""Transparent checks against the primary reference (S1). Run: python validation_report.py"""
from data import preset_s1
from model import run_all

def rows():
    p=preset_s1(); r=run_all(p); y=r["yields"]; a=r["annual"]; en=r["energy"]
    return [
      ("Wet OPW feed rate (kg/h)",280.0,p.feed.F_w,"published base-case input"),
      ("Oil yield (kg/t wet OPW)",6.07,y["oil_kg_per_t"],"S1 Table 7 simulation yield; used as model input"),
      ("Pectin yield (kg/t wet OPW)",22.75,y["pectin_kg_per_t_wet"],"S1 Table 7; converted to dry-feed basis for internal calculation"),
      ("Biogas yield (Nm3/t wet OPW)",77.72,y["biogas_Nm3_per_t"],"S1 Table 7 comparison target; model prediction is independently calculated"),
      ("SEC (MJ/kg wet OPW)",2.93,en["Q_sec"]/p.feed.F_w,"S1 Table 8"),
      ("Annual operating hours (h/y)",7920,a["H_y"],"explicit modelling assumption: 330 days/y"),
    ]

def main():
    print(f"{'Metric':38s}{'Reference':>14s}{'Model':>14s}  Note")
    for name,ref,val,note in rows(): print(f"{name:38s}{ref:14.3f}{val:14.3f}  {note}")
    print("\nImportant: pectin basis conversion is derived; biogas is a model prediction, not forced to match S1.")
if __name__=="__main__": main()
