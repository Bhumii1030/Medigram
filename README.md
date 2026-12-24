# Medigram

**Clinical medication timing meets planetary health.**

RxLoop is an educational decision-support prototype for patients and caregivers in India. It resolves Indian brand-name medicines to their active ingredients, screens for drug–drug interactions, checks whether a food or supplement clashes with dose times, suggests safe alternatives, estimates the greenhouse-gas footprint of a meal, and explains how to dispose of medicine packaging.

> **Medical disclaimer.** RxLoop is an educational prototype and **not medical advice**. The interaction data is a subset and the timing rules are curated by hand, so *no result does not mean safe*. Confirm medicines, food spacing and disposal with a doctor or pharmacist. Do not enter real patient information.

## 1. Why RxLoop?

- **Absorption problems are easy to cause.** Drug labels tell patients to separate some medicines from dairy, calcium, iron, antacids or food (for example ciprofloxacin and levothyroxine), but prescriptions rarely say so.
- **When a food is not allowed, people need an alternative right now,** and ideally one with a lower carbon footprint.
- **Packaging advice is missing.** Blister strips, plastic bottles, glass droppers and expired medicines each need a different disposal route, and households rarely see that next to their prescription.

## 2. Features

### Tab 1: Medicine check
- **Brand to generic.** Resolves names such as *Ciplox 500* or *Thyronorm 50mcg* to active ingredients. If a name matches products with different ingredients (for example *Glycomet*), the app asks you to pick one and never guesses. Unknown names show suggestions and are not checked.
- **Drug–drug interactions.** Checks ingredient pairs against a **subset** of DDInter 2.0 (ATC classes A, B and H). It skips pairs that are the intended ingredients of a single combination tablet, flags the same ingredient in two products, and reports ungraded interactions separately from graded ones.
- **Meal-timing notes** from curated rules, each with a source link and a verification badge.
- **Packaging and disposal.** Infers the pack type from the product's pack-size label (blister, plastic bottle or glass dropper) and shows material, decomposition risk and Indian disposal guidance, plus a warning about leftover or expired tablets.

### Tab 2: Can I eat this now?
- **Directional windows.** Each rule has separate "hours before the dose" and "hours after the dose" limits, evaluated around the clock (including past midnight).
- **Meal versus standalone.** Dairy and calcium-fortified juice are only flagged when eaten on their own, matching the ciprofloxacin label.
- **Earliest safe time.** `wait_until` is the first time every active window has cleared, or the app advises skipping the item if that is more than 12 hours away.
- **Safe alternatives.** After an AVOID, the app re-checks the foods in the catalog (supplements excluded) at that time and lists up to three SAFE options. A footprint is shown **only for foods mapped to an emission factor** (`emission_key` in `data/foods.csv`, a main-ingredient estimate). If none has data, the options are listed without any footprint claim.
- **Refusal on incomplete input.** With no dose times, it says it cannot tell (`NEEDS_DOSE_TIMES`) instead of answering "safe".

### Tab 3: Meal carbon footprint
Enter `food, grams` lines. Each item is matched to a global-average emission factor (kg CO₂e per kg of raw commodity), and the app shows per-item and total emissions. Ambiguous names (for example "beef") are never picked silently, and mixed system boundaries suppress the total.

## 3. Clinical honesty and verification

Facts from drug labels are kept apart from unverified advice in both the data and the interface.

**Timing rules (`data/rules.csv`, 11 rules covering ciprofloxacin, levothyroxine, iron and metformin)**

| Status | Rules | What they say |
|---|---|---|
| Verified against the ciprofloxacin label (2026-12-19) | R001–R003 | Take ciprofloxacin at least 2 hours before or at least 6 hours after calcium, iron, zinc or antacid products; calcium-fortified juice and dairy alone should be avoided, but are fine as part of a meal. |
| `needs_verification` (shown with a ⚠ in the app) | R004–R011 | Iron after milk/calcium/antacids; tea and coffee with iron (advisory); standalone-dairy hours for ciprofloxacin (a conservative assumption, because the label says only "concurrent"); levothyroxine empty-stomach and mineral spacing; metformin with meals; alcohol (advisory). |

Verification here means a student checked each rule against its cited page. It is **not** clinical validation.

**Packaging guide (`data/packaging_guide.csv`).** Expired medicines are "domestic hazardous waste" under the Solid Waste Management Rules 2016. CDSCO's guidance includes a flush list of 17 drugs (mostly opioids and sedatives), none of which are in RxLoop's rules. A `verification` column records what was confirmed, for example that EcoVeda runs a blister recycling programme, and what was not (some recyclers and local collection points).

## 4. Known limitations

- **Interactions:** only ATC classes A, B and H are included, so many real interactions (for example ciprofloxacin with NSAIDs or theophylline) are not covered.
- **Rules:** only four active ingredients have timing rules. Others show "no rules on file".
- **Foods:** a hand-tagged catalog of about 40 items. CO₂e estimates exist only for foods linked to an emission factor.
- **Emissions:** global averages per kg of raw commodity, not recipes and not India-specific. Use them to compare foods, not as exact figures.
- **Brands:** the open brand dataset's original source is unclear and it may contain errors.
- **No clinical validation,** and no real patient data is stored or collected.

## 5. Repository layout

```
app.py                  Streamlit front end (3 tabs)
requirements.txt
src/
  pipeline.py           RxPlatePipeline: resolver + DDI + rules + emissions
  resolver.py           brand and generic resolution
  ddi_engine.py         interaction screening
  rules.py              RuleEngine: directional windows, meal exemptions, wait_until
  emissions.py          gram-based CO2e calculation
data/
  rules.csv             timing rules with sources and verification status
  foods.csv             foods and supplements with clinical tags
  packaging_guide.csv   packaging and disposal guidance with verification notes
data_clean/             brand_aliases.csv, ddi_pairs.csv, emission_factors.csv
notebooks/data_01.ipynb data cleaning and export
tests/                  pipeline, rules, foods, swaps and Streamlit AppTest tests
```

## 6. Data sources, credits and licences

| Resource | Use | Licence / terms |
|---|---|---|
| [DDInter 2.0](https://ddinter2.scbdd.com/) (Release 2024-05-14) — subset covering ATC classes A, B, and H (`data_clean/ddi_pairs.csv`) | © Computational Biology & Drug Design Group (All Rights Reserved); attributed for non-commercial educational & hackathon prototype use |
| Open Indian medicine dataset (`junioralive/Indian-Medicine-Dataset`) | Brand names, compositions and pack sizes in `data_clean/brand_aliases.csv` | MIT (repository licence); origin of the underlying rows not stated |
| [FDA DailyMed](https://dailymed.nlm.nih.gov/) and [MedlinePlus](https://medlineplus.gov/) | Source links and paraphrased facts for timing rules | Linked and paraphrased, not copied. Copyright stays with each publisher (check the page footer) |
| [Our World in Data](https://ourworldindata.org/environmental-impacts-of-food), Poore & Nemecek (2018), *Science* | `data_clean/emission_factors.csv` | CC BY 4.0 |
| [CDSCO disposal guidance](https://cdsco.gov.in/), Solid Waste Management Rules 2016, [EcoVeda case study](https://ic-ce.com/case-study-ecoveda-indias-first-dedicated-medical-blister-recycling-program/) | Packaging and disposal guidance | Public regulatory documents; case study cited |
| AI assistance | 

## 7. Run locally

Python 3.11 or newer.

```bash
git clone https://github.com/Bhumii1030/RX_Loop.git
cd RX_Loop
python -m venv .venv
# Windows PowerShell:  .\.venv\Scripts\Activate.ps1
# macOS / Linux:       source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

## 8. Tests

```bash
python -m pytest -q
```

The suite covers the backend (brand resolution, interactions, rule windows including boundaries and past-midnight wrap), the food catalog (no duplicate aliases, mineral-rich foods not treated as mineral products), the alternatives feature, and the Streamlit screens (`AppTest`).

## 9. Future scope

- Camera scan of blister strips and bottles to read brand, ingredients, expiry and packaging type.
- Meal-photo portion and CO₂e estimation.
- Take-back and plastic-waste-processor lookup by PIN code.
- Full DDInter coverage and an automatic day planner that schedules doses and meals together.