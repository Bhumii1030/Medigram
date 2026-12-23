"""RxLoop: Botanical clinical & sustainability front end on top of RxPlatePipeline.

Run locally:  python -m streamlit run app.py
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import streamlit as st

from src.pipeline import RxPlatePipeline

APP_NAME = "RxLoop"
ROOT = Path(__file__).resolve().parent
TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
DEFAULT_REGIMEN = "Ciplox 500 @ 08:00, 20:00\nThyronorm 50mcg @ 07:00"
DEFAULT_MEAL = "Rice, 150\nOther Pulses, 100\nMilk, 200"
DISCLAIMER = (
    "Educational prototype, **not medical advice**. Confirm everything with your doctor or "
    "pharmacist. Demo only: do not enter real patient information."
)

RX_CSS = """
<style>
:root {
  --rx-bg: #F9F7F1;
  --rx-sidebar: #F2EFE4;
  --rx-card: #FEFEFC;
  --rx-sage-soft: #EBF2EC;
  --rx-sage-border: #CFE0D2;
  --rx-primary: #3A5F49;
  --rx-primary-hover: #2E4D3B;
  --rx-fg: #1F2E25;
  --rx-muted: #617368;
  --rx-border: #E2DEC9;
}

.stApp {
  background-color: var(--rx-bg);
  color: var(--rx-fg);
  font-family: Arial, Helvetica, sans-serif;
}

.block-container {
  max-width: 1120px;
  padding-top: 2rem;
  padding-bottom: 4.5rem;
}

section[data-testid="stSidebar"] {
  background-color: var(--rx-sidebar);
  border-right: 1px solid var(--rx-border);
}

.rx-wordmark {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-bottom: 1.1rem;
  color: #263E30;
  font: 700 21px/1 Georgia, "Times New Roman", serif;
}
.rx-wordmark i {
  font-weight: 400;
  color: #5C836B;
}
.rx-leaf {
  display: inline-grid;
  width: 34px;
  height: 34px;
  place-items: center;
  border-radius: 12px 12px 12px 4px;
  background: var(--rx-primary);
  color: #FAF9F5;
  font: italic 700 17px/1 Georgia, "Times New Roman", serif;
  box-shadow: 0 3px 10px rgba(58, 95, 73, 0.18);
}

.rx-caption-upper {
  color: var(--rx-muted);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.15em;
  text-transform: uppercase;
  margin-bottom: 6px;
}

.rx-kind-note {
  margin-top: 1.2rem;
  padding: 15px 14px;
  border: 1px solid var(--rx-border);
  border-radius: 16px;
  background: #FAF9F4;
}
.rx-kind-note p {
  margin: 0 0 6px;
  color: #2C4235;
  font: 14px/1.5 Georgia, "Times New Roman", serif;
}
.rx-kind-note span {
  color: var(--rx-muted);
  font-size: 11px;
}

.rx-hero {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 1rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--rx-border);
}
.rx-hero h1 {
  margin: 6px 0 6px;
  color: #233B2D;
  font: 400 clamp(28px, 3.2vw, 38px)/1.12 Georgia, "Times New Roman", serif;
  letter-spacing: -0.025em;
}
.rx-hero p {
  margin: 0;
  max-width: 620px;
  color: var(--rx-muted);
  font-size: 13.5px;
  line-height: 1.6;
}
.rx-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 12px;
  border: 1px solid var(--rx-sage-border);
  border-radius: 999px;
  background: var(--rx-sage-soft);
  color: var(--rx-primary);
  font-size: 11px;
  font-weight: 600;
}
.rx-pill-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #4C8563;
}

h2, h3, .stSubheader {
  color: #263E30 !important;
  font-family: Georgia, "Times New Roman", serif !important;
  font-weight: 400 !important;
  letter-spacing: -0.015em;
}

.rx-surface-card {
  padding: 18px 20px;
  margin: 10px 0 14px;
  border: 1px solid var(--rx-border);
  border-radius: 18px;
  background: var(--rx-card);
  box-shadow: 0 7px 24px rgba(65, 72, 58, 0.04);
}
.rx-soft-card {
  padding: 16px 18px;
  margin: 10px 0 14px;
  border: 1px solid var(--rx-sage-border);
  border-radius: 18px;
  background: var(--rx-sage-soft);
}

.stTabs [data-baseweb="tab-list"] {
  gap: 6px;
  padding: 5px;
  border: 1px solid var(--rx-border);
  border-radius: 14px;
  background: var(--rx-card);
  width: fit-content;
  flex-wrap: wrap;
}
.stTabs [data-baseweb="tab"] {
  border-radius: 10px;
  padding: 8px 16px;
  color: var(--rx-muted);
  font-size: 13px;
  font-weight: 600;
  border: none !important;
  background: transparent;
}
.stTabs [aria-selected="true"] {
  background: var(--rx-primary) !important;
  color: #FAF9F5 !important;
  box-shadow: 0 3px 8px rgba(58, 95, 73, 0.16);
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
  display: none !important;
}

.stButton > button[kind="primary"] {
  background-color: var(--rx-primary);
  color: #FAF9F5;
  border: none;
  border-radius: 11px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  box-shadow: 0 3px 10px rgba(58, 95, 73, 0.15);
}
.stButton > button[kind="primary"]:hover {
  background-color: var(--rx-primary-hover);
  color: #FFFFFF;
}

.stTextArea textarea,
.stTextInput input,
.stSelectbox div[data-baseweb="select"] > div,
.stTimeInput input {
  background-color: var(--rx-card) !important;
  border: 1px solid var(--rx-border) !important;
  border-radius: 12px !important;
  color: var(--rx-fg) !important;
}

div[data-testid="stAlert"] {
  border-radius: 14px;
}

div[data-testid="stMetric"] {
  padding: 16px 20px;
  border: 1px solid var(--rx-sage-border);
  border-radius: 18px;
  background: var(--rx-sage-soft);
}
div[data-testid="stMetricValue"] {
  color: #263E30;
  font-family: Georgia, "Times New Roman", serif;
}

div[data-testid="stDataFrame"] {
  border: 1px solid var(--rx-border);
  border-radius: 16px;
  overflow: hidden;
  background: var(--rx-card);
}

@media (max-width: 780px) {
  .block-container {
    padding-left: 1rem;
    padding-right: 1rem;
    padding-top: 1.25rem;
  }
  .stTabs [data-baseweb="tab-list"] {
    width: 100%;
  }
  .stTabs [data-baseweb="tab"] {
    flex: 1 1 auto;
    justify-content: center;
    padding: 8px 10px;
    font-size: 12px;
  }
}
</style>
"""


# --------------------------------------------------------------------------- parsing
def parse_regimen(text: str) -> tuple[list[dict], list[str]]:
    """'Ciplox 500 @ 08:00, 20:00' per line -> [{"query": "Ciplox 500", "times": [...]}], errors."""
    meds, errors = [], []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        name, _, times_part = line.partition("@")
        name = name.strip()
        times = [t.strip() for t in times_part.split(",") if t.strip()]
        bad = [t for t in times if not TIME_RE.match(t)]
        if not name:
            errors.append(f"Line {n}: missing medicine name.")
        elif bad:
            errors.append(f"Line {n}: invalid time {', '.join(bad)} (use 24-hour HH:MM).")
        else:
            meds.append({"query": name, "times": sorted(set(times))})
    return meds, errors


def parse_items(text: str) -> tuple[list[tuple[str, float]], list[str]]:
    """'Rice, 150' per line -> [("Rice", 150.0)], errors."""
    items, errors = [], []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        name, sep, grams = line.rpartition(",")
        try:
            g = float(grams)
        except ValueError:
            g = -1.0
        if not sep or not name.strip() or g < 0:
            errors.append(f"Line {n}: use 'food, grams' (for example: Rice, 150).")
        else:
            items.append((name.strip(), g))
    return items, errors


# --------------------------------------------------------------------------- data
@st.cache_resource(show_spinner="Loading clinical & environmental data...")
def get_pipeline() -> RxPlatePipeline:
    return RxPlatePipeline(ROOT)


@st.cache_data
def foods_table() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "foods.csv")


@st.cache_data
def food_names() -> list[str]:
    return foods_table()["food_name"].tolist()


@st.cache_data
def emission_names() -> list[str]:
    return pd.read_csv(ROOT / "data_clean" / "emission_factors.csv")["food_entity"].tolist()


@st.cache_data
def packaging_guide() -> pd.DataFrame | None:
    path = ROOT / "data" / "packaging_guide.csv"
    return pd.read_csv(path) if path.exists() else None


def infer_pack_type(pack_label: str, fallback_name: str = "") -> str:
    low = f"{pack_label} {fallback_name}".lower()
    if any(w in low for w in ("drop", "drops", "vial", "ampoule", "injection")):
        return "Glass Bottle / Dropper (Syrups / Oral Drops)"
    if any(w in low for w in ("bottle", "syrup", "suspension", "solution", "liquid", "tonic", "ml")):
        return "HDPE / PET Plastic Bottle (Suspensions / Supplements)"
    return "Blister Strip (Tablets / Capsules)"


def confirm_ambiguous(pipe: RxPlatePipeline, meds: list[dict], box) -> list[dict]:
    """Ask the user to pick the exact product whenever a typed name could be several products."""
    out = []
    for i, m in enumerate(meds):
        query = m["query"]
        res = pipe.resolver.resolve(query)
        if res["status"] == "ambiguous":
            labels = {f"{o['brand']}  ({', '.join(o['components'])})": o["brand"] for o in res["options"]}
            pick = box.selectbox(
                f"“{query}” matches several products. Which one do you take?",
                ["Choose one..."] + list(labels),
                key=f"pick_{i}_{query}",
            )
            if pick in labels:
                query = labels[pick]
            if res.get("total_options", 0) > len(labels):
                box.caption(f"Showing {len(labels)} of {res['total_options']} matches. Type more of the name to narrow it.")
        out.append({**m, "query": query})
    return out


def _serving_co2e(pipe: RxPlatePipeline, row) -> float | None:
    """Main-ingredient estimate: serving grams x the factor of the food's `emission_key` (None if unmapped)."""
    key = row.get("emission_key")
    if key is None or pd.isna(key) or not str(key).strip():
        return None
    grams = float(row["serving_grams"]) if pd.notna(row.get("serving_grams")) else 150.0
    return pipe.emissions.evaluate([(str(key).strip(), grams)])["total_kg_co2e"]


def safe_swaps(pipe: RxPlatePipeline, meds: list[dict], eat_time: str, slot: str, exclude_food: str) -> tuple[list[dict], bool]:
    """Up to 3 FOODS (never supplements) that are SAFE now. Returns (swaps, ranked_by_footprint)."""
    df = foods_table()
    requested = df[df["food_name"].str.lower() == exclude_food.lower()]
    requested_co2 = _serving_co2e(pipe, requested.iloc[0]) if len(requested) else None
    safe = []
    for _, row in df.iterrows():
        name = str(row["food_name"])
        if name.lower() == exclude_food.lower() or str(row.get("item_type", "food")) == "supplement":
            continue
        if pipe.can_i_eat(meds, name, eat_time, slot).get("verdict") == "SAFE":
            grams = float(row["serving_grams"]) if pd.notna(row.get("serving_grams")) else 150.0
            safe.append({"food": name, "grams": int(grams), "co2e": _serving_co2e(pipe, row)})
    with_data = [x for x in safe if x["co2e"] is not None]
    if requested_co2 is not None:
        with_data = [x for x in with_data if x["co2e"] < requested_co2]
    if with_data:
        return sorted(with_data, key=lambda x: x["co2e"])[:3], True
    return safe[:3], False


# --------------------------------------------------------------------------- rendering
CARD_SECTIONS = [("how", "How to take it"), ("tell", "Tell your doctor first if you have or take"),
                 ("side", "Common side effects"), ("missed", "If you miss a dose")]


def show_medicine_cards(review: dict) -> None:
    """Safety information for medicines the user already takes. It never suggests a medicine."""
    names = sorted({c for m in review["medications"] if m["status"] == "matched" for c in m["components"]})
    if not names:
        return
    cards = pd.read_csv(ROOT / "data" / "medicine_cards.csv")
    st.subheader("Safety information for your medicines")
    st.caption("Summarised from MedlinePlus by the project team, not reviewed by a clinician, and not complete. "
               "In an emergency in India, call 112.")
    for name in names:
        card = cards[cards["ingredient"] == name]
        if card.empty:
            st.caption(f"No safety card for {name} yet. Ask your pharmacist.")
            continue
        with st.expander(f"{name.title()}: warnings, side effects and how to take it"):
            urgent = card[card["section"] == "urgent"]["text"]
            st.error("**Get medical help / important warnings**\n\n" + "\n".join(f"- {t}" for t in urgent))
            for key, title in CARD_SECTIONS:
                st.markdown(f"**{title}**\n\n" + "\n".join(f"- {t}" for t in card[card["section"] == key]["text"]))
            st.markdown(f"[Read the full page on MedlinePlus]({card['source_url'].iloc[0]})")


def show_review(review: dict, pipe: RxPlatePipeline | None = None) -> None:
    st.markdown('<div class="rx-caption-upper">Recognised Regimen</div>', unsafe_allow_html=True)
    rows = []
    for m in review["medications"]:
        rows.append({
            "You typed": m["query"],
            "Matched as": m.get("brand") if m["status"] == "matched" else "-",
            "Ingredients": ", ".join(m["components"]) or "-",
            "Dose times": ", ".join(m.get("times", [])) or "none given",
            "Status": {"matched": "recognised", "ambiguous": "needs your choice",
                       "not_found": "not found"}[m["status"]],
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    for m in review["not_found"]:
        hint = f" Did you mean: {', '.join(m['suggestions'])}?" if m.get("suggestions") else ""
        st.warning(f"“{m['query']}” was not found, so it was NOT checked.{hint} Ask your pharmacist.")
    if review["needs_confirmation"]:
        st.warning("Some medicines need your choice in the sidebar before they can be checked.")

    show_medicine_cards(review)

    ddi = review["ddi"]
    st.subheader("Medicine-to-medicine interactions")
    hg = ddi["highest_graded"]
    if hg == "Major":
        st.error(ddi["summary"])
    elif hg or ddi["counts"].get("reported_ungraded"):
        st.warning(ddi["summary"])
    else:
        st.info(ddi["summary"])
    for d in ddi["duplicate_ingredients"]:
        st.warning(f"**{d['ingredient']}** is in {d['count']} of your products ({', '.join(d['brands'])}). "
                   "Possible double dosing: ask your pharmacist.")
    if ddi["interactions"]:
        st.dataframe(pd.DataFrame([{
            "Pair": " + ".join(x["pair"]),
            "Result": x["state"].replace("_", " "),
            "Severity": x["severity"] or "-",
            "Brands": "; ".join(f"{k}: {', '.join(v)}" for k, v in x["brands_involved"].items()),
        } for x in ddi["interactions"]]), hide_index=True, width="stretch")
        if any(x["state"] == "not_in_database" for x in ddi["interactions"]):
            st.caption(ddi["interactions"][0]["note"] if ddi["interactions"][0]["note"] else "")

    if review["spacing_clashes"]:
        st.subheader("Timing between your medicines")
        for x in review["spacing_clashes"]:
            why = " ".join(sorted({k["guidance"] for k in x["conflicts"]}))
            clear = f" The rules clear from {x['clear_from']}." if x["clear_from"] else ""
            st.error(f"**{x['medicine']}** at {x['time']} is too close to another medicine. {why}{clear} "
                     "Confirm any timing change with your pharmacist.")

    st.subheader("Meal-timing notes")
    if review["with_food_notes"]:
        for n in review["with_food_notes"]:
            flag = "" if n["status"].startswith("verified") else "  ⚠ source not yet verified"
            st.markdown(f"- **{n['drug']}**: {n['guidance']} ([source]({n['source_url']})){flag}")
    else:
        st.caption("No meal-timing notes on file for these medicines.")
    if review["uncovered_components"]:
        st.info("No food-timing rules on file for: " + ", ".join(review["uncovered_components"])
                + ". Ask your pharmacist.")

    guide_raw = packaging_guide()
    recognized = [m for m in review["medications"] if m["status"] == "matched"]
    if guide_raw is not None and recognized:
        st.subheader("Packaging decomposition, safe disposal & circular programmes")
        guide_df = guide_raw.set_index("pack_type")
        pack_rows = []
        matched_types = []
        for m in recognized:
            label = m.get("brand") or m["query"]
            pack_size = m.get("pack_size_label") or ""
            if not pack_size and pipe is not None:
                resolved = pipe.resolver.resolve(label)
                pack_size = resolved.get("pack_size_label") or ""
            ptype = infer_pack_type(pack_size, label)
            matched_types.append(ptype)
            info = guide_df.loc[ptype]
            pack_rows.append({
                "Medicine": label,
                "Pack Size": pack_size or "-",
                "Pack Category": ptype,
                "Material": info["material"],
                "Safe Reuse / Disposal": info["reuse_and_disposal"],
            })
        st.dataframe(pd.DataFrame(pack_rows), hide_index=True, width="stretch")
        leftover = guide_raw[guide_raw["pack_type"].str.startswith("Unused")]
        if len(leftover):
            u = leftover.iloc[0]
            st.warning(f"**Leftover or expired tablets?** {u['reuse_and_disposal']} "
                       f"([CDSCO guidance]({u['reference_url']}))")
        with st.expander("Decomposition impact, disposal rules & verification notes"):
            for ptype in dict.fromkeys(matched_types):
                info = guide_df.loc[ptype]
                ver = info.get("verification", "")
                ver_txt = f"\n- **Verification note:** {ver}" if pd.notna(ver) and str(ver).strip() else ""
                st.markdown(
                    f"**{ptype}** (`{info['material']}`)\n"
                    f"- **Decomposition risk:** {info['decomposition_risk']}\n"
                    f"- **Circular programmes:** {info['indian_startups_and_recyclers']} "
                    f"([source]({info['reference_url']})){ver_txt}"
                )
            if "Unused / Expired Medicines (All Formats)" in guide_df.index:
                unused = guide_df.loc["Unused / Expired Medicines (All Formats)"]
                st.markdown(
                    f"**Unused / Expired Doses:** {unused['reuse_and_disposal']} "
                    f"([CDSCO guidance]({unused['reference_url']}))"
                )


def show_verdict(res: dict, pipe: RxPlatePipeline, meds: list[dict], eat_time: str, slot: str) -> None:
    v = res["verdict"]
    if v == "SAFE":
        st.success(f"✅ **SAFE**: {res['food']} at {res['eat_time']} no clash found with the rules on file for your dose times.")
    elif v == "CANNOT_CHECK":
        st.warning(f"⚠️ **CAN'T CHECK** {res['food']} at {res['eat_time']}. Do not treat this as safe. "
                   + " ".join(res["unchecked"]) + " Ask your pharmacist.")
    elif v == "AVOID":
        wait = res.get("wait_until")
        tail = (f" Earliest safe time: **{wait}**." if wait
                else " No safe time in the next 12 hours: skip it today.")
        st.error(f"⛔ **AVOID**: {res['food']} at {res['eat_time']}.{tail}")
        for c in res["conflicts"]:
            st.markdown(f"- **{c['rule_id']}**, {c['drug']} dose at {c['dose_time']}: {c['guidance']} "
                        f"([source]({c['source_url']}), status `{c['rule_status']}`)")
        if any(not c["rule_status"].startswith("verified") for c in res["conflicts"]):
            st.caption("⚠ At least one rule used here is still awaiting source verification.")

        swaps, ranked = safe_swaps(pipe, meds, eat_time, slot, res["food"])
        if swaps and ranked:
            lines = [f"**{x['food']}** (~{x['co2e']:.3f} kg CO₂e per {x['grams']} g)" for x in swaps]
            st.info("🌱 **Safe options with the lowest estimated footprint right now** "
                    "(main-ingredient estimate): " + " · ".join(lines))
        elif swaps:
            st.info("**Safe options right now:** " + " · ".join(f"**{x['food']}**" for x in swaps))
    elif v == "NEEDS_DOSE_TIMES":
        st.warning("Add dose times for: " + ", ".join(res["drugs"]) + ". Without them I can't say what is safe.")
    elif v == "UNKNOWN_FOOD":
        st.info("I don't have that food yet. Ask your pharmacist.")
    elif v == "AMBIGUOUS_FOOD":
        st.info("Which one do you mean? " + ", ".join(res["candidates"]))
    if res.get("warning"):
        st.warning(res["warning"])
    if res.get("no_rules_on_file_for"):
        st.info("No food-timing rules on file for: " + ", ".join(res["no_rules_on_file_for"]) + ".")


def show_emissions(res: dict) -> None:
    rows = []
    for it in res["items"]:
        data = it.get("data")
        if it["status"] == "ambiguous":
            matched = "Which one? " + "; ".join(c["food_entity"] for c in it["candidates"])
        else:
            matched = data["food_entity"] if data else "not found"
        rows.append({
            "Food": it["query"], "Matched as": matched, "Grams": it["grams"],
            "kg CO₂e per kg": data["kg_co2e_per_kg"] if data else None,
            "kg CO₂e": it["kg_co2e"],
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if res["total_kg_co2e"] is not None:
        st.metric("Total for this meal", f"{res['total_kg_co2e']:.3f} kg CO₂e")
    if res["warning"]:
        st.warning(res["warning"])
    if res["system_boundaries"]:
        st.caption("System boundary: " + "; ".join(res["system_boundaries"]))


# --------------------------------------------------------------------------- page
st.set_page_config(page_title=APP_NAME, page_icon="🌿", layout="wide")
st.markdown(RX_CSS, unsafe_allow_html=True)

st.markdown(
    """
    <div class="rx-hero">
      <div>
        <div class="rx-caption-upper">Medication Timing &amp; Planetary Health</div>
        <h1>RxLoop</h1>
        <p>Check your medicines, plan safe meal times around doses, and understand the carbon and packaging footprint of your daily routine.</p>
      </div>
      <div class="rx-pill"><span class="rx-pill-dot"></span>Clinical &amp; Climate Decision Support</div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.warning(DISCLAIMER)

try:
    pipe = get_pipeline()
except FileNotFoundError as e:
    st.error(f"Data file missing: {e}. Run the notebook export first so data_clean/ exists.")
    st.stop()

with st.sidebar:
    st.markdown(
        '<div class="rx-wordmark"><span class="rx-leaf">Rx</span><span>Rx<i>Loop</i></span></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="rx-caption-upper">Your Medicines</div>', unsafe_allow_html=True)
    regimen_text = st.text_area(
        "One per line:  name @ dose times (24-hour)",
        value=DEFAULT_REGIMEN,
        height=140,
        key="regimen_text",
        help="Brand or generic, for example: Ciplox 500 @ 08:00, 20:00",
    )
    meds, regimen_errors = parse_regimen(regimen_text)
    for err in regimen_errors:
        st.error(err)
    meds = confirm_ambiguous(pipe, meds, st)
    st.markdown(
        """
        <div class="rx-kind-note">
          <p>“Small spacing between a tablet and tea or milk protects how well your body absorbs your dose.”</p>
          <span>Use 24-hour HH:MM times (e.g., 08:00, 20:00)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

tab1, tab2, tab3 = st.tabs(["1. Medicine check", "2. Can I eat this now?", "3. Meal carbon footprint"])

with tab1:
    if meds:
        show_review(pipe.review_regimen(meds), pipe)
    else:
        st.info("Enter at least one medicine in the sidebar.")

with tab2:
    st.markdown(
        """
        <div class="rx-soft-card">
          <div class="rx-caption-upper">Real-Time Food &amp; Supplement Timing</div>
          <p style="margin:4px 0 0;color:#2C4235;font-size:13px;">
            Check whether a food, beverage, or supplement clashes with your active dose windows—and find safe lower-CO₂e swaps when it does.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    food = c1.selectbox("Food or supplement", food_names(), key="food")
    slot = c2.radio("Eaten as", ["meal", "snack"], horizontal=True, key="slot",
                    help="Dairy is only a problem with some antibiotics when eaten on its own.")
    eat_time = c3.time_input("At what time?", value=pd.Timestamp("08:30").time(), key="eat_time", step=300)
    if st.button("Check", type="primary", key="eat_btn"):
        if not meds:
            st.info("Enter your medicines and dose times in the sidebar first.")
        else:
            t_str = eat_time.strftime("%H:%M")
            show_verdict(pipe.can_i_eat(meds, food, t_str, slot), pipe, meds, t_str, slot)

with tab3:
    st.markdown(
        """
        <div class="rx-surface-card">
          <div class="rx-caption-upper">Dietary Emissions Estimator</div>
          <p style="margin:4px 0 0;color:#2C4235;font-size:13px;">
            Enter foods and weights, one per line as <code>food, grams</code>, to estimate meal-level kg CO₂e.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    meal_text = st.text_area("Meal", value=DEFAULT_MEAL, height=130, key="meal_text")
    with st.expander("Foods I have emission factors for"):
        st.write(", ".join(sorted(emission_names())))
    if st.button("Calculate", type="primary", key="co2_btn"):
        items, item_errors = parse_items(meal_text)
        for err in item_errors:
            st.error(err)
        if items:
            show_emissions(pipe.emissions.evaluate(items))
    st.caption("Factors are global averages per kg of raw commodity, not recipes. "
               "Treat totals as estimates for comparing foods.")

with st.expander("About, data and limits"):
    st.markdown(
        "- Interactions come from a **subset** of DDInter 2.0 (ATC classes A, B, H): "
        "*no result does not mean safe*.\n"
        "- Brand names come from an open Indian medicine dataset; timing rules are hand-curated from "
        "drug labels, each with a source link and a verification status.\n"
        "- Emission factors: Our World in Data / Poore & Nemecek (2018).\n"
        "- Built with AI assistance. See the README for licences and credits."
    )
