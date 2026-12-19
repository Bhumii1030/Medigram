"""RxLoop: Streamlit front end on top of RxPlatePipeline.

Run locally:  streamlit run app.py     (from the project root, next to src/ and data/)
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
@st.cache_resource(show_spinner="Loading data...")
def get_pipeline() -> RxPlatePipeline:
    return RxPlatePipeline(ROOT)


@st.cache_data
def food_names() -> list[str]:
    return pd.read_csv(ROOT / "data" / "foods.csv")["food_name"].tolist()


@st.cache_data
def emission_names() -> list[str]:
    return pd.read_csv(ROOT / "data_clean" / "emission_factors.csv")["food_entity"].tolist()

@st.cache_data
def packaging_guide() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "packaging_guide.csv")


def infer_pack_type(label: str) -> str:
    low = label.lower()
    if any(w in low for w in ("syrup", "suspension", "solution", "liquid", "tonic", "antacid")):
        return "HDPE / PET Plastic Bottle (Suspensions / Supplements)"
    if any(w in low for w in ("drop", "drops", "vial", "ampoule", "injection")):
        return "Glass Bottle / Dropper (Syrups / Oral Drops)"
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


# --------------------------------------------------------------------------- rendering
def show_review(review: dict) -> None:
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

st.subheader("Packaging decomposition, safe disposal & circular startups")
    recognized = [m for m in review["medications"] if m["status"] == "matched"]
    if recognized:
        guide_df = packaging_guide().set_index("pack_type")
        pack_rows = []
        matched_types = []
        for m in recognized:
            label = m.get("brand") or m["query"]
            ptype = infer_pack_type(label)
            matched_types.append(ptype)
            info = guide_df.loc[ptype]
            pack_rows.append({
                "Medicine": label,
                "Likely Pack": ptype,
                "Material": info["material"],
                "Safe Reuse / Disposal": info["reuse_and_disposal"],
            })
        st.dataframe(pd.DataFrame(pack_rows), hide_index=True, width="stretch")

        with st.expander("Decomposition impact & Indian circular-packaging startups"):
            for ptype in dict.fromkeys(matched_types):
                info = guide_df.loc[ptype]
                st.markdown(
                    f"**{ptype}** (`{info['material']}`)\n"
                    f"- **Decomposition risk:** {info['decomposition_risk']}\n"
                    f"- **Indian startups & recyclers:** {info['indian_startups_and_recyclers']} "
                    f"([reference]({info['reference_url']}))"
                )
            unused = guide_df.loc["Unused / Expired Medicines (All Formats)"]
            st.markdown(
                f"**Leftover / Expired Doses:** {unused['reuse_and_disposal']} "
                f"([CPCB guidelines]({unused['reference_url']}))"
            )
            
def show_verdict(res: dict) -> None:
    v = res["verdict"]
    if v == "SAFE":
        st.success(f"✅ **SAFE**: {res['food']} at {res['eat_time']} does not clash with your dose times.")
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
st.set_page_config(page_title=APP_NAME, page_icon="💊", layout="wide")
st.title(f"💊 {APP_NAME}")
st.caption("Check your medicines, plan safe meal times around them, and see the carbon cost of what you eat.")
st.warning(DISCLAIMER)

try:
    pipe = get_pipeline()
except FileNotFoundError as e:
    st.error(f"Data file missing: {e}. Run the notebook export first so data_clean/ exists.")
    st.stop()

with st.sidebar:
    st.header("Your medicines")
    regimen_text = st.text_area(
        "One per line:  name @ dose times (24-hour)",
        value=DEFAULT_REGIMEN, height=140, key="regimen_text",
        help="Brand or generic, for example: Ciplox 500 @ 08:00, 20:00",
    )
    meds, regimen_errors = parse_regimen(regimen_text)
    for err in regimen_errors:
        st.error(err)
    meds = confirm_ambiguous(pipe, meds, st)

tab1, tab2, tab3 = st.tabs(["1. Medicine check", "2. Can I eat this now?", "3. Meal carbon footprint"])

with tab1:
    if meds:
        show_review(pipe.review_regimen(meds))
    else:
        st.info("Enter at least one medicine in the sidebar.")

with tab2:
    c1, c2, c3 = st.columns(3)
    food = c1.selectbox("Food or supplement", food_names(), key="food")
    slot = c2.radio("Eaten as", ["meal", "snack"], horizontal=True, key="slot",
                    help="Dairy is only a problem with some antibiotics when eaten on its own.")
    eat_time = c3.time_input("At what time?", value=pd.Timestamp("08:30").time(), key="eat_time", step=300)
    if st.button("Check", type="primary", key="eat_btn"):
        if not meds:
            st.info("Enter your medicines and dose times in the sidebar first.")
        else:
            show_verdict(pipe.can_i_eat(meds, food, eat_time.strftime("%H:%M"), slot))

with tab3:
    st.write("Enter foods and weights, one per line: `food, grams`.")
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

