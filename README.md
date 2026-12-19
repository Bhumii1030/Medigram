# RX_Loop
**Clinical Medication Timing Meets Planetary Health**

RxLoop is an interactive clinical-and-sustainability decision-support prototype. It helps patients and caregivers in India check brand-to-generic medicine regimens, detect drug–drug interactions and food–drug timing conflicts, discover safe lower-carbon meal swaps, estimate meal greenhouse-gas footprints ($\text{kg CO}_2\text{e}$), and dispose of pharmaceutical packaging responsibly.

> **Medical Disclaimer:** RxLoop is an educational prototype and **not medical advice**. Interaction databases and curated rules are incomplete; *no result does not mean safe*. Always confirm medication schedules, food spacing, and disposal instructions with a licensed doctor or pharmacist. Do not enter real patient-identifying information.

---

## 1. Why RxLoop?

Managing multiple daily medications often involves overlapping timing constraints—such as spacing antibiotics or thyroid hormones away from dairy, tea, calcium, or iron—alongside everyday dietary and environmental choices:

1. **Clinical absorption risks:** Taking ciprofloxacin with standalone milk or calcium-fortified juice, or taking levothyroxine too close to breakfast or supplements, can markedly reduce drug absorption.
2. **Climate-aligned swaps:** When a food or beverage is unsafe at a given hour, patients need immediate, safe alternatives that also carry a lower dietary carbon footprint.
3. **Pharmaceutical packaging waste:** Multi-layer tablet blister strips, plastic suspension bottles, glass droppers, and unused medicines require distinct disposal pathways under Indian waste rules—yet households rarely see packaging guidance alongside their prescriptions.

---

## 2. Core Features

### Tab 1 — Medicine & DDI Check
* **Indian Brand-to-Generic Resolution:** Resolves Indian commercial brand names (e.g., `Ciplox 500`, `Thyronorm 50mcg`) to active generic ingredients and `pack_size_label` metadata, with interactive disambiguation dropdowns when a query matches multiple formulations (e.g., `Glycomet`).
* **Drug–Drug Interaction (DDI) Screening:** Checks resolved active ingredients against a curated subset of **DDInter 2.0** (ATC classes **A** – Alimentary tract & metabolism, **B** – Blood & blood-forming organs, **H** – Systemic hormonal preparations) and alerts users to duplicate active ingredients across combination brands.
* **Meal-Timing & Advisory Notes:** Surfaces drug-level food advisories with direct links to FDA DailyMed / MedlinePlus drug monographs and transparent verification badges.
* **Packaging Decomposition, Safe Disposal & Circular Programmes:** Infers packaging formats from `pack_size_label` and product naming (`Blister Strip`, `HDPE / PET Plastic Bottle`, `Glass Bottle / Dropper`, plus `Unused / Expired Medicines`), detailing material composition, decomposition risks, Indian regulatory guidance (Solid Waste Management Rules 2016 & CDSCO), circular recycling initiatives, and explicit verification notes.

### Tab 2 — Can I Eat This Now? (Food–Drug Timing + Low-$\text{CO}_2\text{e}$ Swaps)
* **Directional Separation Windows:** Evaluates `min_before_dose_hours` and `min_after_dose_hours` independently across 24-hour wrap-around schedules (including asymmetric rules such as oral iron taken at least 2 hours *after* milk/calcium/antacids, but unrestricted afterward).
* **Meal vs. Standalone (`snack`) Context:** Distinguishes standalone dairy (`dairy_alone`) and calcium-fortified juice (`fortified_juice`) from mixed meals (`meal`), matching FDA ciprofloxacin label guidance.
* **Earliest Safe Time (`wait_until`):** Calculates the exact timestamp when all active conflict windows clear (or advises skipping for the day if no safe window opens within 12 hours).
* **Safe & Lower-Footprint Swaps:** Whenever an item returns `AVOID`, RxLoop automatically checks the remaining 40-item Indian food catalog at that exact timestamp and recommends up to three `SAFE` alternatives ranked by lowest estimated $\text{kg CO}_2\text{e}$.
* **Safety Refusal on Incomplete Input:** Refuses to guess if dose times are omitted (`NEEDS_DOSE_TIMES`).

### Tab 3 — Meal Carbon Footprint Estimator
* **Gram-Based $\text{kg CO}_2\text{e}$ Calculation:** Parses `food, grams` lines, matches items against raw commodity emission factors, and displays per-item and total meal greenhouse-gas emissions alongside explicit cradle-to-retail system-boundary caveats.

---

## 3. Clinical Honesty & Data Verification

RxLoop separates confirmed drug-label facts from unverified or general advisories directly in both the datasets and the user interface:

* **Timing Rules (`data/rules.csv`):**
  * **Verified (`verified_2026-12-19`):** `R001`–`R003` (ciprofloxacin separation windows of 2 hours before / 6 hours after cations, fortified juice standalone restriction, and meal allowance) are verified directly against the FDA DailyMed ciprofloxacin label.
  * **Needs Verification / Advisory (`needs_verification`):** `R004`–`R011` (one-directional iron spacing, tea/coffee tannin advisory with iron, standalone dairy hours for ciprofloxacin, levothyroxine spacing/empty-stomach rules, and metformin meal/alcohol guidance) are flagged with a `⚠ source not yet verified` indicator in the UI until confirmed against primary label wording.
* **Packaging Guide (`data/packaging_guide.csv`):**
  * Distinguishes **Type I borosilicate** vs. **Type III soda-lime** pharmaceutical glass.
  * Reflects **Solid Waste Management Rules 2016** (Definition 17: expired/discarded medicines classified as *domestic hazardous waste*) and **CDSCO** disposal guidance (including CDSCO's 17-drug flush list exception, none of which appear in RxLoop's current formulary).
  * Includes a dedicated `verification` column documenting what was confirmed (e.g., EcoVeda's blister recycling programme via ICCE and Social Impact Award case studies) versus unverified local collection entities.

---

## 4. Repository Architecture

```text
rxloop/
├── app.py                        # Streamlit frontend (botanical UI, 3 tabs, low-CO2e swaps, packaging guide)
├── requirements.txt              # Python dependencies
├── README.md                     # Project documentation, data licences & future scope
├── .streamlit/
│   └── config.toml               # Custom light botanical theme configuration
├── src/
│   ├── __init__.py
│   ├── pipeline.py               # RxPlatePipeline orchestrating resolver, DDI, rules, and emissions
│   ├── rules.py                  # RuleEngine (directional windows, meal exemptions, wait_until solver)
│   └── ...                       # Brand resolver, DDI screener, and emissions evaluator modules
├── data/
│   ├── rules.csv                 # 11 clinical food–drug separation, meal-timing & advisory rules
│   ├── foods.csv                 # 40 Indian foods, beverages & supplements with clinical tags & serving grams
│   └── packaging_guide.csv       # Pharma packaging decomposition, disposal rules & verification notes
├── data_clean/
│   ├── brand_aliases.csv         # Indian brand-to-generic lookup with pack_size_label metadata
│   ├── ddi_pairs.csv             # DDInter 2.0 interaction subset (ATC classes A, B, H)
│   └── emission_factors.csv      # Food commodity emission factors (kg CO2e per kg)
├── notebooks/
│   └── data_01.ipynb             # Data cleaning & preparation notebook
└── tests/
    ├── conftest.py               # Pytest path configuration for src/
    ├── test_pipeline.py          # End-to-end backend pipeline tests
    ├── test_rules.py             # Core rule engine & clock-wrap arithmetic tests
    ├── test_rules_updates.py     # Directional iron, fortified juice, plain tea & cation tests
    └── test_app.py               # 9 Streamlit AppTest UI & interaction tests
```
---

## 5. Data Sources, Credits & Licences

| Dataset / Resource | Source & Scope | Licence / Terms |
| :--- | :--- | :--- |
| **Drug–Drug Interactions** | [DDInter 2.0](https://ddinter2.scbdd.com/) — subset covering ATC classes A, B, and H (`data_clean/ddi_pairs.csv`) | Open academic database for research & educational use |
| **Indian Brand & Pack Dataset** | Open Indian Medicine Dataset (`data_clean/brand_aliases.csv`) for brand-to-generic & `pack_size_label` mapping | Open dataset attribution in repository |
| **Clinical Food–Drug Timing** | [FDA DailyMed](https://dailymed.nlm.nih.gov/) & [MedlinePlus](https://medlineplus.gov/) (U.S. National Library of Medicine) | Public Domain (U.S. Government works) |
| **Dietary Carbon Footprints** | [Our World in Data](https://ourworldindata.org/environmental-impacts-of-food) / Poore & Nemecek (2018), *Science* (`data_clean/emission_factors.csv`) | Creative Commons Attribution 4.0 (**CC BY 4.0**) |
| **Packaging & Disposal Guidance** | [CDSCO Disposal Guidance](https://cdsco.gov.in/), Solid Waste Management Rules 2016 (MoEFCC, India), and [EcoVeda Case Studies](https://ic-ce.com/case-study-ecoveda-indias-first-dedicated-medical-blister-recycling-program/) | Public regulatory documents & open case study citations |
| **AI Development Assistance** | Built with code, verification, and UI design assistance from **Claude** (Anthropic) and **Gemini** (Google) | Acknowledged per GenHacks disclosure guidelines |

---

## 6. Local Setup & Automated Tests

### Prerequisites
* Python 3.11+

### Installation & Running Locally
```powershell
git clone [https://github.com/Bhumii1030/RX_Loop.git](https://github.com/Bhumii1030/RX_Loop.git)
cd RX_Loop
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run app.py
```

### Running the Test Suite (40 Tests)
RxLoop includes 31 backend pipeline/rule unit tests and 9 automated `AppTest` UI tests:
```powershell
python -m pytest
```


## 7. Future Scope

* **Camera OCR Blister & Bottle Scanner:** Add mobile camera OCR so users can scan medicine blister strips or syrup bottles to automatically extract brand names, active generic ingredients, expiry dates, and packaging polymer/glass categories (`PVC-Alu`, `#2 HDPE`, Type I/III glass) without manual typing.
* **Plate Photo Portion & $\text{CO}_2\text{e}$ Estimation:** Estimate Indian dish portions and meal-level $\text{kg CO}_2\text{e}$ directly from a single meal photograph.
* **Hyperlocal Take-Back & PWP Locator:** Integrate geospatial lookup for municipal domestic hazardous waste deposit centres and CPCB-registered Plastic Waste Processors (PWPs) by PIN code.
* **Full DDInter & Multi-Day Regimen Planner:** Expand DDI coverage beyond ATC classes A, B, and H and add automated conflict-free daily meal-and-dose scheduling.
