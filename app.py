from __future__ import annotations

from datetime import time as dt_time
import inspect
from pathlib import Path
import pandas as pd
import streamlit as st

from src.pipeline import RxPlatePipeline

st.set_page_config(
    page_title="RxPlate | Medication-Food Safety & Meal CO₂e",
    page_icon="💊",
    layout="wide",
)

ROOT = Path(__file__).resolve().parent
FOODS_CSV = ROOT / "data" / "foods.csv"


@st.cache_resource
def load_pipeline() -> RxPlatePipeline:
    return RxPlatePipeline()


@st.cache_data
def load_foods_df() -> pd.DataFrame:
    return pd.read_csv(FOODS_CSV)


def _get_subengine(pipeline: RxPlatePipeline, candidates: list[str]):
    for name in candidates:
        if hasattr(pipeline, name):
            return getattr(pipeline, name)
    return None


def _call_compatible(fn, **kwargs):
    sig = inspect.signature(fn)
    params = sig.parameters
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return fn(**kwargs)
    filtered = {k: v for k, v in kwargs.items() if k in params}
    return fn(**filtered)


def _parse_times_csv(raw: str) -> list[str]:
    cleaned = []
    for part in raw.split(","):
        t = part.strip()
        if not t:
            continue
        hh, mm = t.split(":")
        h_int, m_int = int(hh), int(mm)
        if not (0 <= h_int <= 23 and 0 <= m_int <= 59):
            raise ValueError(f"Out-of-range time: {t}")
        cleaned.append(f"{h_int:02d}:{m_int:02d}")
    return cleaned


pipeline = load_pipeline()
foods_df = load_foods_df()
rule_engine = _get_subengine(pipeline, ["rule_engine", "rules"])
brand_resolver = _get_subengine(pipeline, ["brand_resolver", "resolver"])
ddi_engine = _get_subengine(pipeline, ["ddi_engine", "ddi"])
emission_calc = _get_subengine(pipeline, ["emission_calculator", "emissions"])

st.title("RxPlate")
st.caption(
    "Clinical food-drug timing checker, interaction screener, and Indian meal carbon footprint estimator."
)
st.info(
    "**Clinical Disclaimer:** RxPlate is an informational decision-support prototype built on FDA/DailyMed labels, "
    "MedlinePlus, and DDInter (ATC A, B, H). It is not medical advice—always confirm timing or regimen changes with a doctor or pharmacist."
)

if "active_regimen" not in st.session_state:
    st.session_state["active_regimen"] = {
        "ciprofloxacin": ["08:00", "20:00"],
        "levothyroxine": ["07:00"],
    }

tab_meds, tab_food, tab_co2 = st.tabs(
    [
        "1. Medication & DDI Check",
        "2. Can I Eat This Now?",
        "3. Meal Carbon Footprint",
    ]
)

# ---------------------------------------------------------------------------
# TAB 1: MEDICATION RESOLUTION, DDI & MEAL-TIMING NOTES
# ---------------------------------------------------------------------------
with tab_meds:
    st.subheader("Enter Current Medications & Dose Schedule")
    st.write(
        "Enter Indian brand names (e.g., `Ciplox 500`, `Thyronorm 50`, `Shelcal 500`, `Glycomet 500`) "
        "or generic drug names along with daily dose times in 24-hour `HH:MM` format."
    )

    default_rows = [
        {"medicine": "Ciplox 500", "times": "08:00, 20:00"},
        {"medicine": "Thyronorm 50", "times": "07:00"},
        {"medicine": "", "times": ""},
    ]

    med_inputs: list[tuple[str, str]] = []
    for idx, row in enumerate(default_rows):
        c1, c2 = st.columns([2, 2])
        with c1:
            med_name = st.text_input(
                f"Medicine {idx + 1}",
                value=row["medicine"],
                key=f"med_name_{idx}",
                placeholder="e.g., Ciplox 500 or Metformin",
            )
        with c2:
            med_times = st.text_input(
                f"Dose times (HH:MM, comma-separated)",
                value=row["times"],
                key=f"med_times_{idx}",
                placeholder="e.g., 08:00, 20:00",
            )
        if med_name.strip():
            med_inputs.append((med_name.strip(), med_times.strip()))

    resolved_regimen: dict[str, list[str]] = {}
    resolved_records: list[dict] = []
    parse_errors: list[str] = []

    for idx, (query, raw_times) in enumerate(med_inputs):
        try:
            parsed_times = _parse_times_csv(raw_times) if raw_times else []
        except Exception as exc:
            parse_errors.append(f"**{query}**: invalid time format (`{exc}`). Use `HH:MM`, e.g. `08:00, 20:00`.")
            continue

        res = None
        if brand_resolver and hasattr(brand_resolver, "resolve"):
            res = brand_resolver.resolve(query)
        elif hasattr(pipeline, "resolve_brand"):
            res = pipeline.resolve_brand(query)

        if res is None:
            generic = query.lower()
            resolved_regimen.setdefault(generic, []).extend(parsed_times)
            resolved_records.append({"query": query, "status": "resolved", "generic": generic, "times": parsed_times})
            continue

        status = res.get("status", "unknown")
        if status in ("matched", "resolved", "exact", "generic"):
            generics = res.get("generics") or res.get("ingredients") or [res.get("generic", query.lower())]
            if isinstance(generics, str):
                generics = [generics]
            for g in generics:
                g_clean = str(g).strip().lower()
                resolved_regimen.setdefault(g_clean, []).extend(parsed_times)
            resolved_records.append(
                {
                    "query": query,
                    "status": "resolved",
                    "generic": ", ".join(generics),
                    "times": parsed_times,
                    "raw": res,
                }
            )
        elif status == "ambiguous":
            candidates = res.get("candidates", [])
            options = [
                c if isinstance(c, str) else c.get("brand_name") or c.get("generic") or str(c)
                for c in candidates
            ]
            st.warning(f"**'{query}'** matches multiple formulations. Select the exact product:")
            picked = st.selectbox(
                f"Clarify '{query}'",
                options=options,
                key=f"ambig_pick_{idx}_{query}",
            )
            if picked and brand_resolver and hasattr(brand_resolver, "resolve"):
                sub_res = brand_resolver.resolve(picked)
                sub_generics = sub_res.get("generics") or [picked.lower()]
                for g in sub_generics:
                    resolved_regimen.setdefault(str(g).strip().lower(), []).extend(parsed_times)
                resolved_records.append(
                    {
                        "query": f"{query} → {picked}",
                        "status": "resolved",
                        "generic": ", ".join(sub_generics),
                        "times": parsed_times,
                    }
                )
        else:
            st.error(f"Could not match **'{query}'** in the Indian brand database. Try a generic name.")

    for err in parse_errors:
        st.error(err)

    if resolved_regimen:
        st.session_state["active_regimen"] = {
            drug: sorted(set(times)) for drug, times in resolved_regimen.items()
        }

        st.markdown("### Resolved Regimen")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Input": r["query"],
                        "Active Generic(s)": r["generic"],
                        "Dose Times": ", ".join(r["times"]) if r["times"] else "Not set",
                    }
                    for r in resolved_records
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )

        # Cross-product DDI check
        st.markdown("### Drug-Drug Interaction (DDI) Screening")
        if ddi_engine:
            ddi_fn = getattr(ddi_engine, "check_regimen", None) or getattr(ddi_engine, "check", None)
            if ddi_fn:
                ddi_res = _call_compatible(
                    ddi_fn,
                    regimen=st.session_state["active_regimen"],
                    drugs=list(st.session_state["active_regimen"].keys()),
                    products=resolved_records,
                )
                summary = ddi_res.get("summary_text") or ddi_res.get("summary") or "DDI check complete."
                interactions = ddi_res.get("interactions", [])
                if interactions:
                    st.warning(summary)
                    for item in interactions:
                        sev = item.get("severity", item.get("level", "Interaction"))
                        pair = f"{item.get('drug_a', '')} + {item.get('drug_b', '')}".strip(" +")
                        st.markdown(f"- **{sev}** ({pair}): {item.get('description', item)}")
                else:
                    st.info(summary)

        # Meal-timing and advisory notes
        if rule_engine and hasattr(rule_engine, "with_food_notes"):
            notes = rule_engine.with_food_notes(st.session_state["active_regimen"])
            if notes:
                st.markdown("### General Meal-Timing & Dietary Advisories")
                for n in notes:
                    badge = "✅ Verified" if str(n["status"]).startswith("verified") else "⚠️ Needs verification"
                    st.markdown(
                        f"- **[{n['rule_id']}] {n['drug'].title()}** ({badge}): {n['guidance']} "
                        f"([Source]({n['source_url']}))"
                    )

# ---------------------------------------------------------------------------
# TAB 2: CAN I EAT THIS NOW?
# ---------------------------------------------------------------------------
with tab_food:
    st.subheader("Check Food & Supplement Timing Against Your Doses")

    active_reg = st.session_state.get("active_regimen", {})
    if active_reg:
        reg_summary = " | ".join(
            f"**{d.title()}**: {', '.join(t) if t else 'no dose times set'}"
            for d, t in active_reg.items()
        )
        st.caption(f"Active regimen from Tab 1: {reg_summary}")
    else:
        st.warning("No active regimen set in Tab 1 yet. Add a medicine in Tab 1 first.")

    col_a, col_b, col_c = st.columns([2, 1, 1])
    with col_a:
        food_options = ["Custom search..."] + sorted(foods_df["food_name"].dropna().tolist())
        selected_option = st.selectbox("Choose a food or supplement", options=food_options, index=1)
        if selected_option == "Custom search...":
            food_query = st.text_input("Type food or alias (e.g., milk, paneer, idli, shelcal)", value="milk")
        else:
            food_query = selected_option

    with col_b:
        eat_dt = st.time_input("Planned eating time", value=dt_time(8, 30), step=300)
        eat_time_str = eat_dt.strftime("%H:%M")

    with col_c:
        slot_type = st.radio(
            "Context",
            options=["meal", "snack"],
            help="Dairy (like milk or paneer) eaten as part of a full meal is allowed with ciprofloxacin, whereas standalone dairy is flagged.",
        )

    if rule_engine and active_reg and food_query.strip():
        result = rule_engine.can_i_eat(
            food_name=food_query.strip(),
            eat_time=eat_time_str,
            regimen=active_reg,
            slot_type=slot_type,
        )
        verdict = result["verdict"]

        if verdict == "SAFE":
            st.success(
                f"**SAFE** to have **{result['food']}** ({slot_type}) at **{eat_time_str}** with your current dose schedule."
            )
            st.caption(f"Matched tags: `{', '.join(result.get('tags', []))}`")

        elif verdict == "AVOID":
            wait_msg = f" — **Wait until {result['wait_until']}**" if result.get("wait_until") else ""
            st.error(f"**AVOID** **{result['food']}** ({slot_type}) at **{eat_time_str}**{wait_msg}")

            for c in result["conflicts"]:
                badge = "✅ Verified" if str(c["rule_status"]).startswith("verified") else "⚠️ Needs verification"
                with st.container(border=True):
                    st.markdown(
                        f"**Rule {c['rule_id']} — {c['drug'].title()} (dose at {c['dose_time']})** · `{badge}`"
                    )
                    st.write(c["guidance"])
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Trigger Tag(s)", ", ".join(c["matched_tags"]))
                    m2.metric("Safe Before Dose", c["safe_before"] or "N/A")
                    m3.metric("Safe After Dose", c["safe_after"] or "N/A")
                    st.markdown(f"[Label / Clinical Source]({c['source_url']})")

        elif verdict == "AMBIGUOUS_FOOD":
            st.warning(
                f"**'{food_query}'** matches multiple items: {', '.join(result.get('candidates', []))}. "
                "Select the exact item from the dropdown above."
            )
        else:
            st.info(
                f"**'{food_query}'** is not in `data/foods.csv` yet. Pick an item from the dropdown above."
            )

# ---------------------------------------------------------------------------
# TAB 3: MEAL CARBON FOOTPRINT
# ---------------------------------------------------------------------------
with tab_co2:
    st.subheader("Estimate Meal Carbon Footprint (kg CO₂e)")
    st.write("Select Indian dishes and portion sizes (in grams) to compute dish-level and total meal emissions.")

    edible_df = foods_df[foods_df["co2e_per_serving"].notna()].copy()
    dish_names = edible_df["food_name"].tolist()

    preset_items = [
        ("Whole Wheat Roti", 80),
        ("Dal Tadka", 200),
        ("Curd / Dahi", 150),
    ]

    meal_items: list[tuple[str, float]] = []
    for i in range(4):
        c1, c2 = st.columns([3, 1])
        default_dish = preset_items[i][0] if i < len(preset_items) and preset_items[i][0] in dish_names else "(None)"
        default_grams = preset_items[i][1] if i < len(preset_items) else 150

        with c1:
            choices = ["(None)"] + dish_names
            idx = choices.index(default_dish) if default_dish in choices else 0
            dish = st.selectbox(f"Item {i + 1}", options=choices, index=idx, key=f"co2_dish_{i}")
        with c2:
            grams = st.number_input(
                "Grams",
                min_value=0,
                max_value=2000,
                value=int(default_grams),
                step=10,
                key=f"co2_grams_{i}",
            )
        if dish != "(None)" and grams > 0:
            meal_items.append((dish, float(grams)))

    if meal_items:
        rows = []
        total_co2 = 0.0
        for dish, grams in meal_items:
            match_row = edible_df[edible_df["food_name"] == dish].iloc[0]
            base_g = float(match_row["serving_grams"])
            base_co2 = float(match_row["co2e_per_serving"])
            scaled_co2 = (grams / base_g) * base_co2 if base_g > 0 else 0.0
            total_co2 += scaled_co2
            rows.append(
                {
                    "Dish": dish,
                    "Portion (g)": int(grams),
                    "Reference Serving (g)": int(base_g),
                    "CO₂e (kg)": round(scaled_co2, 3),
                }
            )

        st.metric("Total Meal Carbon Footprint", f"{total_co2:.3f} kg CO₂e")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.caption(
            "Note: Emission factors reflect cradle-to-farm-gate / regional ingredient estimates and exclude household cooking fuel unless specified."
        )
