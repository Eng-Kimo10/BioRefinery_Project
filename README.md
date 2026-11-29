# Orange Peel Waste (OPW) Integrated Biorefinery — Engineering Simulation & Streamlit GUI

Python simulation model (`data.py`, `model.py`, `economics.py`, `validation_report.py`, `test_model.py`) paired with an 8-page **Streamlit** engineering GUI (`app.py`, `gui/`).

Primary reference **S1**: Ortiz-Sanchez et al. (2021), *Biomass Conversion and Biorefinery*, 11:645–659 (`DOI: 10.1007/s13399-020-00627-y`).
Supplementary references: **S2** Arango-Manrique et al. (2024), *Processes*, 12:2298; **S3** Medina-Herrera et al. (2024), *Biomass*, 4:784–808.

---

## Application Pages (`app.py`)
1. **Overview Dashboard** — Biorefinery overview, key hourly & annual KPIs (`H_effective = H_op × CF`), simplified PFD, feed composition, and dynamic **Download Excel Report** (`.xlsx`) and **Download Plant Report (Word)** (`.docx`) buttons.
2. **Process Flow Diagram** — Animated engineering SVG flowsheet (S1 Fig. 1 & Table 1) showing quantified streams and unquantified auxiliary/recycle streams by route without invented flow rates.
3. **Process Inputs** — Active numerical inputs (`[P]`, `[D]`, `[A]`) and a read-only **Reference Operating Conditions** table (`T_dist`, `T_hyd`, `T_dig`, `IS`, `src_oil = "fat"`, `c_SHMP`, `r_E`, `x_E`, `RME`).
4. **Process Simulation** — Stage-by-stage hourly and annual results (`model.run_all`), inoculum VS requirement (`IS × m_VS`), Digestate & Overall Plant Mass Closure assessment, Partial Material Flow Summary, and Scenario Sensitivity Analysis (`leach.ext`, `rho_w1`).
5. **Energy Analysis** — Top-down SEC (`2.93 MJ/kg wet OPW`) stage allocation, **Gross Methane Energy Potential** (`E_bg`), and **Exported Methane Energy** (`E_export = V_CH4 × (1 - f_int) × LHV_CH4`, chemical LHV basis).
6. **Preliminary Economic Assessment** — Blank user-entered product prices (`USD/kg`, source & year) computing preliminary gross product sales potential only (no OPEX, margin, CAPEX, NPV, or IRR).
7. **Mathematical Model** — Exact model equations, variables, units, sources, and scientific classifications.
8. **Python Code** — Read-only syntax-highlighted viewer for project source modules (`gui/exports.py` included).

---

## Model Scope & Exports
- **Active vs. Reference-Only**: Operating temperatures (`T_dist`, `T_hyd`, `T_dig`), `src_oil = "fat"` bookkeeping proxy, `c_SHMP`, `r_E`, `x_E`, and `RME` are read-only reference conditions; `IS = 0.4` is used only for the derived inoculum VS requirement.
- **Partial Mass Closure & Digestate**: LP steam (`s_oil`), citric acid (`c_CA`), SHMP, external ethanol makeup (`eta_E`, `r_w`), wet inoculum (`f_VS_inoc`), nutrients (`c_nut`), and AD dilution water (`W_dil`) are not modeled (`None`). Consequently, final digestate mass and overall plant mass closure (%) remain incomplete (`None`), and `wastewater_pectin` is reported as a *Simplified Remaining Liquid Stream*.
- **Dynamic Exports (`gui/exports.py`)**: Excel (`.xlsx` via `openpyxl`: `Inputs`, `Simulation Results`, `Annual Production`, `Energy & Economics`) and Word (`.docx` via `python-docx`: 10-section report with title page and page numbers) reflect the live application state without fabricating missing values.

---

## Running Locally & Testing

```bash
pip install -r requirements.txt
streamlit run app.py
```

Run tests and standalone benchmark script:

```bash
python -m pytest -q test_model.py
python -m pytest -v
python validation_report.py
```
