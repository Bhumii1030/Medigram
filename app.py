"""Medigram: Friendly healthcare & planetary-health companion on top of RxPlatePipeline.

Run locally:  python -m streamlit run app.py
"""
from __future__ import annotations

import base64
import html
import json
import mimetypes
import re
import time
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.pipeline import RxPlatePipeline

APP_NAME = "Medigram"
ROOT = Path(__file__).resolve().parent
TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
DEFAULT_REGIMEN = "Ciplox 500 @ 08:00"
DEFAULT_MEAL = "Rice, 150\nOther Pulses, 100\nMilk, 200"
TAB_LABELS = [
    "1. Add medicines",
    "2. Medicine check",
    "3. Can I eat this now?",
    "4. Meal carbon footprint",
    "5. Packaging & disposal",
]


def _hero_image_data_uri() -> str:
    candidates = [
        ROOT / "asset" / "p1.png",
        ROOT / "asset" / "p1.jpg",
        ROOT / "asset" / "p1.jpeg",
        ROOT / "asset" / "p1.webp",
        ROOT / "assets" / "p1.png",
    ]
    for folder in (ROOT / "asset", ROOT / "assets"):
        if folder.exists():
            candidates.extend(sorted(folder.glob("p1.*")))
    for p in candidates:
        if p.is_file():
            mime = mimetypes.guess_type(p.name)[0] or "image/png"
            encoded = base64.b64encode(p.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{encoded}"
    return ""


def build_css() -> str:
    return """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Nunito:wght@600;700;800&display=swap');

:root {
  --mg-bg: #FAFAF6;
  --mg-card: #FFFFFF;
  --mg-primary: #319B91;
  --mg-primary-dark: #257A72;
  --mg-sage: #DCEFE5;
  --mg-sage-border: #BFE0D0;
  --mg-coral: #F28C82;
  --mg-text: #263238;
  --mg-muted: #546E7A;
  --mg-border: #DCE7E2;
}

@keyframes floatGentle {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-6px); }
}

@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}

@media (prefers-reduced-motion: reduce) {
  .mg-hero-img, .mg-card { animation: none !important; transition: none !important; }
}

section[data-testid="stSidebar"],
button[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
  display: none !important;
}

.stApp {
  background-color: var(--mg-bg);
  color: var(--mg-text);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.block-container {
  max-width: 1080px;
  padding-top: 1.4rem;
  padding-bottom: 4.5rem;
}

h1, h2, h3, .stSubheader {
  color: var(--mg-text) !important;
  font-family: 'Nunito', 'Inter', sans-serif !important;
  font-weight: 700 !important;
  letter-spacing: -0.01em;
}

.mg-eyebrow {
  color: var(--mg-primary-dark);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.mg-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  background: linear-gradient(135deg, #FFFFFF 0%, var(--mg-sage) 100%);
  border: 1px solid var(--mg-sage-border);
  border-radius: 22px;
  padding: 1.45rem 1.8rem;
  margin-bottom: 0.9rem;
  box-shadow: 0 6px 22px rgba(38, 50, 56, 0.05);
  animation: fadeSlideIn 0.35s ease-out;
}
.mg-hero-copy {
  flex: 1.45;
}
.mg-hero-copy h1 {
  margin: 4px 0 8px;
  font-size: clamp(25px, 2.9vw, 34px);
  line-height: 1.18;
  color: var(--mg-text);
}
.mg-hero-copy p {
  margin: 0 0 10px;
  color: #37474F;
  font-size: 14px;
  line-height: 1.55;
}
.mg-hero-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}
.mg-mini-pill {
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid var(--mg-sage-border);
  border-radius: 999px;
  padding: 5px 11px;
  font-size: 12px;
  font-weight: 600;
  color: var(--mg-text);
}
.mg-hero-media {
  flex: 0.85;
  display: flex;
  justify-content: center;
  align-items: center;
}
.mg-hero-img {
  max-height: 200px;
  width: auto;
  border-radius: 16px;
  animation: floatGentle 4.2s ease-in-out infinite;
}

.mg-card,
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--mg-card);
  border: 1px solid var(--mg-border) !important;
  border-radius: 18px !important;
  padding: 15px 18px;
  margin: 8px 0 12px;
  box-shadow: 0 3px 14px rgba(38, 50, 56, 0.04);
  animation: fadeSlideIn 0.25s ease-out;
}

div.element-container:has(iframe[height="0"]),
div[data-testid="stElementContainer"]:has(iframe[height="0"]) {
  display: none !important;
  margin: 0 !important;
  padding: 0 !important;
}

.mg-matched-pill {
  display: inline-block;
  margin: 2px 0 8px;
  padding: 4px 11px;
  border-radius: 999px;
  background: var(--mg-sage);
  border: 1px solid var(--mg-sage-border);
  color: var(--mg-primary-dark);
  font-size: 12px;
  font-weight: 600;
}

.mg-stat-card {
  background: var(--mg-card);
  border: 1px solid var(--mg-sage-border);
  border-top: 4px solid var(--mg-primary);
  border-radius: 16px;
  padding: 13px 16px;
  margin-bottom: 0.85rem;
}
.mg-stat-card span {
  display: block;
  color: var(--mg-muted);
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.07em;
}
.mg-stat-card strong {
  display: block;
  margin-top: 4px;
  color: var(--mg-text);
  font: 700 19px/1.2 'Nunito', sans-serif;
}

.mg-timeline-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 9px 14px;
  margin-bottom: 6px;
  background: var(--mg-card);
  border: 1px solid var(--mg-border);
  border-radius: 12px;
  font-size: 13px;
}
.mg-time-chip {
  font-weight: 700;
  color: var(--mg-primary-dark);
  background: var(--mg-sage);
  border: 1px solid var(--mg-sage-border);
  padding: 3px 9px;
  border-radius: 8px;
  white-space: nowrap;
}

.mg-bar-row {
  margin-bottom: 10px;
}
.mg-bar-meta {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  margin-bottom: 4px;
}
.mg-bar-track {
  width: 100%;
  height: 11px;
  background: #E8F0EC;
  border-radius: 999px;
  overflow: hidden;
}
.mg-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: var(--mg-primary);
}
.mg-bar-fill.top {
  background: var(--mg-coral);
}

.stTabs [data-baseweb="tab-list"] {
  gap: 6px;
  padding: 5px;
  border: 1px solid var(--mg-border);
  border-radius: 14px;
  background: var(--mg-card);
  width: fit-content;
  flex-wrap: wrap;
}
.stTabs [data-baseweb="tab"] {
  border-radius: 10px;
  padding: 8px 14px;
  color: var(--mg-muted);
  font-size: 13px;
  font-weight: 600;
  border: none !important;
  background: transparent;
}
.stTabs [aria-selected="true"] {
  background: var(--mg-primary) !important;
  color: #FFFFFF !important;
  box-shadow: 0 3px 10px rgba(49, 155, 145, 0.22);
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
  display: none !important;
}

.stButton > button {
  border-radius: 12px;
  transition: transform 0.12s ease, box-shadow 0.12s ease;
}
.stButton > button:hover {
  transform: translateY(-1px);
}
.stButton > button[kind="primary"] {
  background-color: var(--mg-primary);
  color: #FFFFFF;
  border: none;
  font-weight: 600;
  box-shadow: 0 3px 10px rgba(49, 155, 145, 0.22);
}
.stButton > button[kind="primary"]:hover {
  background-color: var(--mg-primary-dark);
  color: #FFFFFF;
}

.stTextArea textarea,
.stTextInput input,
.stSelectbox div[data-baseweb="select"] > div,
.stTimeInput input,
.stNumberInput input {
  background-color: #FFFFFF !important;
  border: 1px solid var(--mg-border) !important;
  border-radius: 12px !important;
  color: var(--mg-text) !important;
}

div[data-testid="stAlert"] {
  border-radius: 14px;
}

div[data-testid="stMetric"] {
  padding: 15px 18px;
  border: 1px solid var(--mg-sage-border);
  border-radius: 16px;
  background: var(--mg-sage);
}
div[data-testid="stMetricValue"] {
  color: var(--mg-text);
  font-family: 'Nunito', sans-serif;
}

div[data-testid="stDataFrame"] {
  border: 1px solid var(--mg-border);
  border-radius: 14px;
  overflow: hidden;
  background: #FFFFFF;
}

@media (max-width: 820px) {
  .mg-hero {
    flex-direction: column;
    text-align: left;
    padding: 1.25rem;
  }
  .mg-hero-img {
    max-height: 155px;
  }
}

@media print {
  .stButton, .stTabs [data-baseweb="tab-list"] {
    display: none !important;
  }
}
#mg-autocomplete-menu {
  position: fixed;
  z-index: 999999;
  background: #FFFFFF;
  border: 1px solid #BFE0D0;
  border-radius: 14px;
  box-shadow: 0 12px 28px rgba(38, 50, 56, 0.14);
  max-height: 260px;
  overflow-y: auto;
  padding: 5px;
  display: none;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}
.mg-ac-item {
  padding: 9px 12px;
  border-radius: 10px;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: #263238;
}
.mg-ac-item:hover,
.mg-ac-item.active {
  background: #DCEFE5;
  color: #1D4D47;
}
.mg-ac-brand {
  font-weight: 600;
}
.mg-ac-comp {
  font-size: 11.5px;
  color: #546E7A;
  text-align: right;
}
</style>
"""


# --------------------------------------------------------------------------- helpers & card sync
def to_24h(hour_12: int, minute: int, period: str) -> str:
    h24 = (hour_12 % 12) + (12 if period.upper() == "PM" else 0)
    return f"{h24:02d}:{minute:02d}"


def request_tab(index: int) -> None:
    st.session_state["_goto_tab"] = (index, time.time_ns())


def _regimen_to_cards(text: str) -> list[dict]:
    cards = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        name, _, times_part = line.partition("@")
        times = [t.strip() for t in times_part.split(",") if t.strip()]
        cards.append({"name": name.strip(), "strength": "", "times": times if times else ["08:00"]})
    return cards or [{"name": "", "strength": "", "times": ["08:00"]}]


def _cards_to_regimen(cards: list[dict]) -> str:
    lines = []
    for c in cards:
        base = c.get("name", "").strip()
        strength = c.get("strength", "").strip()
        full_name = f"{base} {strength}".strip() if strength and strength.lower() not in base.lower() else base
        times = [t.strip() for t in c.get("times", []) if t.strip()]
        if full_name or times:
            if times:
                lines.append(f"{full_name} @ {', '.join(times)}")
            else:
                lines.append(full_name)
    return "\n".join(lines)


def ensure_card_state() -> None:
    if "regimen_text" not in st.session_state:
        st.session_state["regimen_text"] = DEFAULT_REGIMEN
    current_text = st.session_state["regimen_text"]
    if "med_cards" not in st.session_state or st.session_state.get("_synced_regimen_text") != current_text:
        st.session_state["med_cards"] = _regimen_to_cards(current_text)
        st.session_state["_synced_regimen_text"] = current_text


def sync_cards_to_regimen() -> None:
    cards = st.session_state.get("med_cards", [])
    for idx, card in enumerate(cards):
        name_key = f"card_name_{idx}"
        str_key = f"card_str_{idx}"
        if name_key in st.session_state:
            v = st.session_state[name_key]
            card["name"] = "" if v == "Select medicine..." else v
        if str_key in st.session_state:
            card["strength"] = st.session_state[str_key]
        fmt = st.session_state.get(f"card_fmt_{idx}", "12h (AM/PM)")
        orig_times = card.get("times", ["08:00"])
        first_t = orig_times[0] if orig_times else "08:00"
        if fmt == "12h (AM/PM)":
            if f"card_h12_{idx}" in st.session_state:
                first_t = to_24h(
                    int(st.session_state[f"card_h12_{idx}"]),
                    int(st.session_state.get(f"card_min_{idx}", 0)),
                    str(st.session_state.get(f"card_ampm_{idx}", "AM")),
                )
        else:
            if f"card_h24_{idx}" in st.session_state:
                h24 = int(st.session_state[f"card_h24_{idx}"])
                m24 = int(st.session_state.get(f"card_m24_{idx}", 0))
                first_t = f"{h24:02d}:{m24:02d}"
        card["times"] = [first_t] + orig_times[1:]
    txt = _cards_to_regimen(cards)
    st.session_state["regimen_text"] = txt
    st.session_state["_synced_regimen_text"] = txt


def apply_brand_suggestion(idx: int, widget_key: str, label_to_brand: dict[str, str]) -> None:
    chosen = st.session_state.get(widget_key)
    if chosen and chosen in label_to_brand:
        brand_val = label_to_brand[chosen]
        st.session_state["med_cards"][idx]["name"] = brand_val
        st.session_state["med_cards"][idx]["strength"] = ""
        st.session_state[f"card_name_{idx}"] = brand_val
        st.session_state[f"card_str_{idx}"] = ""
        txt = _cards_to_regimen(st.session_state["med_cards"])
        st.session_state["regimen_text"] = txt
        st.session_state["_synced_regimen_text"] = txt


def add_medicine_card() -> None:
    sync_cards_to_regimen()
    st.session_state["med_cards"].append({"name": "", "strength": "", "times": ["08:00"]})
    txt = _cards_to_regimen(st.session_state["med_cards"])
    st.session_state["regimen_text"] = txt
    st.session_state["_synced_regimen_text"] = txt


def remove_medicine_card(idx: int) -> None:
    sync_cards_to_regimen()
    if len(st.session_state["med_cards"]) > 1:
        st.session_state["med_cards"].pop(idx)
    txt = _cards_to_regimen(st.session_state["med_cards"])
    st.session_state["regimen_text"] = txt
    st.session_state["_synced_regimen_text"] = txt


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
            errors.append(f"Line {n}: Please enter a medicine name.")
        elif bad:
            errors.append(f"Line {n}: invalid time {', '.join(bad)} (use 24-hour HH:MM).")
        else:
            meds.append({"query": name, "times": sorted(set(times))})
    return meds, errors


def confirm_ambiguous(pipe: RxPlatePipeline, meds: list[dict], box) -> list[dict]:
    """Ask the user to pick the exact product whenever a typed name could be several products."""
    out = []
    for i, m in enumerate(meds):
        query = m["query"]
        res = pipe.resolver.resolve(query)
        if res["status"] == "ambiguous":
            labels = {f"{o['brand']}  ({', '.join(o['components'])})": o["brand"] for o in res["options"]}
            pick = box.selectbox(
                f"You entered '{query}' - it matches several products. Which one do you take?",
                ["Choose one..."] + list(labels),
                key=f"pick_{i}_{query}",
            )
            if pick in labels:
                query = labels[pick]
                if i < len(st.session_state.get("med_cards", [])):
                    st.session_state["med_cards"][i]["name"] = query
            if res.get("total_options", 0) > len(labels):
                box.caption(f"Showing {len(labels)} of {res['total_options']} matches. Type more of the name to narrow it.")
        out.append({**m, "query": query})
    return out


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
        if not sep or not name.strip() or g <= 0:
            errors.append(f"Line {n}: use 'food, grams' with a positive weight (for example: Rice, 150).")
        else:
            items.append((name.strip(), g))
    return items, errors


# --------------------------------------------------------------------------- data
@st.cache_resource(show_spinner="Loading clinical & environmental data...")
def get_pipeline() -> RxPlatePipeline:
    return RxPlatePipeline(ROOT)


@st.cache_data
def brand_lookup_rows() -> list[tuple[str, str]]:
    """Return deduplicated (display_label, canonical_brand) pairs from brand_aliases.csv."""
    for rel in ("data_clean/brand_aliases.csv",):
        path = ROOT / rel
        if not path.exists():
            continue
        df = pd.read_csv(path)
        cols = {c.lower(): c for c in df.columns}
        brand_col = next((cols[k] for k in ("brand", "brand_name", "alias", "name") if k in cols), df.columns[0])
        comp_col = next((cols[k] for k in ("components", "generic", "salt", "active_ingredients") if k in cols), None)
        seen: set[str] = set()
        out: list[tuple[str, str]] = []
        for _, row in df.iterrows():
            b = str(row[brand_col]).strip()
            if not b or b.lower() == "nan" or b.lower() in seen:
                continue
            seen.add(b.lower())
            comp = str(row[comp_col]).strip() if comp_col and pd.notna(row[comp_col]) else ""
            label = f"{b}  ({comp})" if comp and comp.lower() != "nan" else b
            out.append((label, b))
        if out:
            return out
    return []


def matching_brand_options(typed: str, extra_suggestions: list[str] | None = None, limit: int = 12) -> dict[str, str]:
    q = typed.strip().lower()
    if len(q) < 2:
        return {}
    prefix_hits: list[tuple[str, str]] = []
    sub_hits: list[tuple[str, str]] = []
    for label, brand in brand_lookup_rows():
        low_b = brand.lower()
        low_l = label.lower()
        if low_b.startswith(q):
            prefix_hits.append((label, brand))
        elif q in low_l:
            sub_hits.append((label, brand))
    combined: dict[str, str] = {}
    for s in extra_suggestions or []:
        s_clean = s.strip()
        if s_clean:
            combined[s_clean] = s_clean
    for label, brand in (prefix_hits + sub_hits)[:limit]:
        combined.setdefault(label, brand)
    return combined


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
CARD_SECTIONS = [
    ("how", "How to take it"),
    ("tell", "Tell your doctor first if you have or take"),
    ("side", "Common side effects"),
    ("missed", "If you miss a dose"),
]


def show_medicine_cards(review: dict) -> None:
    """Safety information for medicines the user already takes. It never suggests a medicine."""
    names = sorted({c for m in review["medications"] if m["status"] == "matched" for c in m["components"]})
    if not names:
        return
    cards = pd.read_csv(ROOT / "data" / "medicine_cards.csv")
    st.subheader("Safety information for your medicines")
    st.caption(
        "Summarised from MedlinePlus by the project team, not reviewed by a clinician, and not complete. "
        "In an emergency in India, call 112."
    )
    for name in names:
        card = cards[cards["ingredient"] == name]
        if card.empty:
            st.caption(f"No safety card for {name} yet — no dedicated patient information card is currently available. Ask your pharmacist.")
            continue
        with st.expander(f"{name.title()}: warnings, side effects and how to take it"):
            urgent = card[card["section"] == "urgent"]["text"]
            st.error("**Get medical help / important warnings**\n\n" + "\n".join(f"- {t}" for t in urgent))
            for key, title in CARD_SECTIONS:
                st.markdown(f"**{title}**\n\n" + "\n".join(f"- {t}" for t in card[card["section"] == key]["text"]))
            st.markdown(f"[Read the full page on MedlinePlus]({card['source_url'].iloc[0]})")


def show_daily_timeline(pipe: RxPlatePipeline, meds: list[dict], review: dict) -> None:
    """Visual 24-hour routine & safe-eating checkpoints."""
    st.subheader("24-hour routine & safe-eating windows")
    events: list[tuple[str, str, str]] = []
    for m in review["medications"]:
        label = m.get("brand") or m["query"]
        for t in m.get("times", []):
            events.append((t, f"💊 Dose: {label}", "Scheduled medicine"))

    all_foods = food_names()
    milk_item = next((f for f in all_foods if "cow milk" in f.lower()), None)
    rice_item = next((f for f in all_foods if "rice" in f.lower()), None)
    checkpoints = [
        ("07:30", "☕ Morning Tea / Milk", milk_item, "snack"),
        ("09:00", "🍽️ Breakfast (Mixed Meal)", rice_item, "meal"),
        ("13:30", "🍛 Lunch (Mixed Meal)", rice_item, "meal"),
        ("20:30", "🍲 Dinner (Mixed Meal)", rice_item, "meal"),
    ]
    for t_str, slot_label, check_food, slot_type in checkpoints:
        if not check_food:
            continue
        res = pipe.can_i_eat(meds, check_food, t_str, slot_type)
        v = res.get("verdict")
        if v == "SAFE":
            status = "✅ SAFE (no clash on file)"
        elif v == "AVOID":
            wait = res.get("wait_until")
            status = f"⛔ AVOID (clear from {wait})" if wait else "⛔ AVOID (skip today)"
        elif v == "NEEDS_DOSE_TIMES":
            status = "⚠️ Needs dose times"
        else:
            status = "⚠️ Cannot verify (unrecognised/unconfirmed medicine)"
        events.append((t_str, slot_label, status))

    events.sort(key=lambda x: x[0])
    html_rows = "".join(
        f'<div class="mg-timeline-row"><span><span class="mg-time-chip">{html.escape(t)}</span> &nbsp; <b>{html.escape(ev)}</b></span>'
        f"<span>{html.escape(st_txt)}</span></div>"
        for t, ev, st_txt in events
    )
    st.markdown(html_rows, unsafe_allow_html=True)


def show_review(review: dict, pipe: RxPlatePipeline | None = None, meds: list[dict] | None = None) -> None:
    matched_count = sum(1 for m in review["medications"] if m["status"] == "matched")
    total_count = len(review["medications"])
    clash_count = len(review["spacing_clashes"])
    ddi_status = review["ddi"]["highest_graded"] or "No major graded clash"

    c1, c2, c3 = st.columns(3)
    c1.markdown(
        f'<div class="mg-stat-card"><span>Medicines Recognised</span><strong>{matched_count} of {total_count}</strong></div>',
        unsafe_allow_html=True,
    )
    c2.markdown(
        f'<div class="mg-stat-card"><span>Spacing Clashes</span><strong>{"None detected" if clash_count == 0 else f"{clash_count} clash(es)"}</strong></div>',
        unsafe_allow_html=True,
    )
    c3.markdown(
        f'<div class="mg-stat-card"><span>DDI Severity</span><strong>{html.escape(str(ddi_status))}</strong></div>',
        unsafe_allow_html=True,
    )

    st.subheader("Your Medicine Review")
    st.caption("Here's what we understood from your medicine list.")
    rows = []
    for m in review["medications"]:
        rows.append({
            "You typed": m["query"],
            "Matched as": m.get("brand") if m["status"] == "matched" else "-",
            "Ingredients": ", ".join(m["components"]) or "-",
            "Dose times": ", ".join(m.get("times", [])) or "none given",
            "Status": {"matched": "recognised", "ambiguous": "needs your choice", "not_found": "not found"}[m["status"]],
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    if pipe is not None and meds:
        show_daily_timeline(pipe, meds, review)

    show_medicine_cards(review)

    ddi = review["ddi"]
    st.subheader("Do Your Medicines Work Well Together?")
    hg = ddi["highest_graded"]
    if hg == "Major":
        st.error(ddi["summary"])
    elif hg or ddi["counts"].get("reported_ungraded"):
        st.warning(ddi["summary"])
    else:
        st.info(ddi["summary"])
    for d in ddi["duplicate_ingredients"]:
        st.warning(
            f"Possible duplicate ingredients detected: **{d['ingredient']}** is in {d['count']} of your products "
            f"({', '.join(d['brands'])}). Taking both medicines may accidentally increase your total dose. "
            "Please verify with your doctor or pharmacist."
        )
    if ddi["interactions"]:
        st.dataframe(
            pd.DataFrame([
                {
                    "Pair": " + ".join(x["pair"]),
                    "Result": x["state"].replace("_", " "),
                    "Severity": x["severity"] or "-",
                    "Brands": "; ".join(f"{k}: {', '.join(v)}" for k, v in x["brands_involved"].items()),
                }
                for x in ddi["interactions"]
            ]),
            hide_index=True,
            width="stretch",
        )
        if any(x["state"] == "not_in_database" for x in ddi["interactions"]):
            st.caption(ddi["interactions"][0]["note"] if ddi["interactions"][0]["note"] else "")

    if review["spacing_clashes"]:
        st.subheader("Important: Some Medicines Need a Time Gap")
        for x in review["spacing_clashes"]:
            why = " ".join(sorted({k["guidance"] for k in x["conflicts"]}))
            clear = f" Earliest clear window: **{x['clear_from']}**." if x["clear_from"] else ""
            st.error(
                f"**{x['medicine']}** at {x['time']} is too close to another medicine. {why}{clear} "
                "Confirm any timing change with your pharmacist."
            )

    st.subheader("Meal-timing notes")
    if review["with_food_notes"]:
        for n in review["with_food_notes"]:
            flag = "" if n["status"].startswith("verified") else "  ⚠ Source not yet verified"
            st.markdown(f"- **{n['drug']}**: {n['guidance']} ([source]({n['source_url']})){flag}")
    else:
        st.caption("No meal-timing notes on file for these medicines.")
    if review["uncovered_components"]:
        st.info(
            "Medicines with no food-timing guidance currently on file: "
            + ", ".join(review["uncovered_components"])
            + ". Ask your pharmacist."
        )


def show_packaging_and_summary(review: dict, pipe: RxPlatePipeline) -> None:
    st.subheader("Small Steps for a Greener Tomorrow ♻️")
    st.caption("Medicine packaging needs responsible handling too. Let's see how you can dispose of it safely.")
    guide_raw = packaging_guide()
    recognized = [m for m in review["medications"] if m["status"] == "matched"]
    if guide_raw is not None:
        guide_df = guide_raw.set_index("pack_type")
        matched_types = []
        if recognized:
            pack_rows = []
            for m in recognized:
                label = m.get("brand") or m["query"]
                pack_size = m.get("pack_size_label") or ""
                if not pack_size:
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
        else:
            matched_types = [
                "Blister Strip (Tablets / Capsules)",
                "HDPE / PET Plastic Bottle (Suspensions / Supplements)",
                "Glass Bottle / Dropper (Syrups / Oral Drops)",
            ]
        leftover = guide_raw[guide_raw["pack_type"].str.startswith("Unused")]
        if len(leftover):
            u = leftover.iloc[0]
            st.warning(
                f"**Leftover or expired tablets?** Do not throw leftover or expired medicines into regular household waste, "
                f"drains, or toilets without checking pharmaceutical disposal guidance: {u['reuse_and_disposal']} "
                f"([CDSCO guidance]({u['reference_url']}))"
            )
        with st.expander("Explore the Environmental Impact"):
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

    st.subheader("Your Daily Health & Sustainability Summary")
    last_food = st.session_state.get("_last_food_verdict")
    last_co2 = st.session_state.get("_last_meal_co2")
    summary_payload = {
        "app": APP_NAME,
        "regimen": [
            {
                "query": m["query"],
                "brand": m.get("brand"),
                "ingredients": m.get("components", []),
                "times": m.get("times", []),
                "status": m["status"],
            }
            for m in review["medications"]
        ],
        "spacing_clashes": len(review["spacing_clashes"]),
        "ddi_summary": review["ddi"]["summary"],
        "last_food_check": last_food or "Not run yet",
        "last_meal_footprint_kg_co2e": last_co2 if last_co2 is not None else "Not calculated yet",
    }
    st.markdown(
        f"""
        <div class="mg-card">
          <p style="margin:0 0 6px;"><b>Recognised Medicines:</b> {sum(1 for m in review['medications'] if m['status'] == 'matched')} of {len(review['medications'])}</p>
          <p style="margin:0 0 6px;"><b>Spacing Clashes:</b> {len(review['spacing_clashes'])}</p>
          <p style="margin:0 0 6px;"><b>Interaction Check:</b> {html.escape(review['ddi']['summary'])}</p>
          <p style="margin:0 0 6px;"><b>Latest Food Verdict:</b> {html.escape(str(last_food or 'Check in Can I eat this now?'))}</p>
          <p style="margin:0;"><b>Latest Meal Footprint:</b> {f'{last_co2:.3f} kg CO₂e' if isinstance(last_co2, (int, float)) else 'Calculate in Meal carbon footprint'}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    b1, b2 = st.columns([1, 1])
    with b1:
        st.download_button(
            "Download Summary (JSON)",
            data=json.dumps(summary_payload, indent=2),
            file_name="medigram_summary.json",
            mime="application/json",
            use_container_width=True,
        )
    with b2:
        if st.button("Print Summary for Doctor / Pharmacist", use_container_width=True):
            components.html(f"<script>// {time.time_ns()}\nwindow.parent.print();</script>", height=0)


def show_verdict(res: dict, pipe: RxPlatePipeline, meds: list[dict], eat_time: str, slot: str, food_label: str = "") -> None:
    v = res["verdict"]
    f_name = res.get("food", food_label)
    t_val = res.get("eat_time", eat_time)
    st.session_state["_last_food_verdict"] = f"{f_name} at {t_val} ({slot}) -> {v}"
    if v == "SAFE":
        st.success(
            f"✅ **SAFE**: No food-timing conflict was found in the rules on file (3 of 11 rules label-checked; "
            f"8 unverified) for **{res['food']}** at **{res['eat_time']}**."
        )
    elif v == "CANNOT_CHECK":
        st.warning(
            f"⚠️ **CAN'T CHECK** {res['food']} at {res['eat_time']}. We don't have enough verified information "
            "to give you a reliable answer. Do not treat this as safe. "
            + " ".join(res["unchecked"])
            + " Ask your pharmacist."
        )
    elif v == "AVOID":
        wait = res.get("wait_until")
        tail = (
            f" Earliest safe time: **{wait}**."
            if wait
            else " No safe window opens in the next 12 hours — consult your pharmacist or doctor rather than skipping doses."
        )
        st.error(f"⛔ **AVOID**: Let's wait a little! **{res['food']}** at **{res['eat_time']}** may interfere with your medicine.{tail}")
        for c in res["conflicts"]:
            st.markdown(
                f"- **{c['rule_id']}**, {c['drug']} dose at {c['dose_time']}: {c['guidance']} "
                f"([source]({c['source_url']}), status `{c['rule_status']}`)"
            )
        if any(not c["rule_status"].startswith("verified") for c in res["conflicts"]):
            st.caption("⚠ At least one rule used here is still awaiting source verification.")

        swaps, ranked = safe_swaps(pipe, meds, eat_time, slot, res["food"])
        if swaps and ranked:
            lines = [f"**{x['food']}** (~{x['co2e']:.3f} kg CO₂e per {x['grams']} g)" for x in swaps]
            st.info(
                "🌱 **Safe food alternatives right now (ranked by lowest estimated footprint)** "
                "(check nutritional suitability for your diet): " + " · ".join(lines)
            )
        elif swaps:
            st.info("**Safe food alternatives right now:** " + " · ".join(f"**{x['food']}**" for x in swaps))
    elif v == "NEEDS_DOSE_TIMES":
        st.warning(
            "Add dose times for: "
            + ", ".join(res["drugs"])
            + ". Please add your medicine timing first — without them I can't say what is safe."
        )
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
    valid_items = []
    for it in res["items"]:
        data = it.get("data")
        if it["status"] == "ambiguous":
            matched = "Which one? " + "; ".join(c["food_entity"] for c in it["candidates"])
        else:
            matched = data["food_entity"] if data else "not found"
        rows.append({
            "Food": it["query"],
            "Matched as": matched,
            "Grams": it["grams"],
            "kg CO₂e per kg": data["kg_co2e_per_kg"] if data else None,
            "kg CO₂e": it["kg_co2e"],
        })
        if isinstance(it.get("kg_co2e"), (int, float)) and it["kg_co2e"] > 0:
            valid_items.append((it["query"], float(it["kg_co2e"])))

    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if res["total_kg_co2e"] is not None:
        st.session_state["_last_meal_co2"] = res["total_kg_co2e"]
        st.metric("Total for this meal", f"{res['total_kg_co2e']:.3f} kg CO₂e")
    if valid_items:
        max_val = max(v for _, v in valid_items)
        top_food = max(valid_items, key=lambda x: x[1])[0]
        st.caption(f"Ingredient contribution breakdown (highest contributor: **{top_food}**)")
        bars_html = ['<div class="mg-card">']
        for label, val in valid_items:
            pct = max(4.0, (val / max_val) * 100.0) if max_val > 0 else 0.0
            cls = "mg-bar-fill top" if label == top_food and len(valid_items) > 1 else "mg-bar-fill"
            bars_html.append(
                f'<div class="mg-bar-row"><div class="mg-bar-meta"><span><b>{html.escape(label)}</b></span>'
                f'<span>{val:.3f} kg CO₂e</span></div>'
                f'<div class="mg-bar-track"><div class="{cls}" style="width:{pct:.1f}%"></div></div></div>'
            )
        bars_html.append("</div>")
        st.markdown("".join(bars_html), unsafe_allow_html=True)
    if res["warning"]:
        st.warning(res["warning"])
    if res["system_boundaries"]:
        st.caption("System boundary: " + "; ".join(res["system_boundaries"]))


# --------------------------------------------------------------------------- page
st.set_page_config(page_title=APP_NAME, page_icon="🌿", layout="wide", initial_sidebar_state="collapsed")
st.markdown(build_css(), unsafe_allow_html=True)
ensure_card_state()
st.warning("Educational prototype, **not medical advice**. Confirm with your doctor or pharmacist. Do not enter real patient information.")
uri = _hero_image_data_uri()
hero_media = (
    f'<div class="mg-hero-media"><img src="{uri}" class="mg-hero-img" alt="Medigram healthcare companion" /></div>'
    if uri
    else ""
)
st.markdown(
    f"""
    <div class="mg-hero">
      <div class="mg-hero-copy">
        <div class="mg-eyebrow">Hi! Namaste 🙏 · Personal Medicine &amp; Food Safety Assistant</div>
        <h1>Welcome to Medigram</h1>
        <p>
          We hope you're doing well today! Let's make sure your medicines, meals, and daily routine
          are working together safely—while caring for your environmental footprint.
        </p>
        <div class="mg-hero-pills">
          <span class="mg-mini-pill">💊 Medicine Safety</span>
          <span class="mg-mini-pill">🥗 Food Compatibility</span>
          <span class="mg-mini-pill">🌱 Meal Footprint</span>
          <span class="mg-mini-pill">♻️ Responsible Disposal</span>
        </div>
      </div>
      {hero_media}
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    pipe = get_pipeline()
except FileNotFoundError as e:
    st.error(f"Data file missing: {e}. Run the notebook export first so data_clean/ exists.")
    st.stop()

if "analysis_ready" not in st.session_state:
    st.session_state["analysis_ready"] = False

# SECTION 1: ADD MEDICINES
st.subheader("Let's start with your medicines")
st.caption(
    "Type your medicine name to see matching suggestions, set your intake time, and click + Add Medicine if you take more than one."
)

cards_list = st.session_state["med_cards"]
seen_names: dict[str, int] = {}
for idx, card in enumerate(cards_list):
    with st.container(border=True):
        top_l, top_r = st.columns([5, 1])
        with top_l:
            st.markdown(f"**Medicine {idx + 1}**")
        with top_r:
            if len(cards_list) > 1:
                st.button("Remove", key=f"rm_card_{idx}", on_click=remove_medicine_card, args=(idx,))

        c_name, c_str, c_fmt = st.columns([2.2, 1.1, 1.3])
        c_name.text_input(
            "Medicine / brand name",
            value=card.get("name", ""),
            placeholder="Type any medicine name (e.g. Ciplox, Thyronorm, Shelcal)",
            key=f"card_name_{idx}",
            on_change=sync_cards_to_regimen,
        )
        typed_name = st.session_state.get(f"card_name_{idx}", card.get("name", "")).strip()
        if typed_name:
            q = typed_name.lower()
            all_brands = sorted({b for _, b in brand_lookup_rows()}, key=lambda s: s.lower())
            prefix_hits = [b for b in all_brands if b.lower().startswith(q)]
            sub_hits = [b for b in all_brands if q in b.lower() and b not in prefix_hits]
            suggestions = (prefix_hits + sub_hits)[:40]
            if suggestions and not (len(suggestions) == 1 and suggestions[0].lower() == q):
                pick_key = f"quick_suggest_{idx}"
                def _apply_quick(i=idx, k=pick_key):
                    chosen = st.session_state.get(k, "")
                    if chosen and chosen != "Pick a matching suggestion...":
                        st.session_state["med_cards"][i]["name"] = chosen
                        st.session_state[f"card_name_{i}"] = chosen
                        st.session_state["regimen_text"] = _cards_to_regimen(st.session_state["med_cards"])
                        st.session_state["_synced_regimen_text"] = st.session_state["regimen_text"]
                        st.session_state[k] = "Pick a matching suggestion..."
                st.selectbox(
                    f"Matching suggestions for '{typed_name}'",
                    ["Pick a matching suggestion..."] + suggestions,
                    key=pick_key,
                    on_change=_apply_quick,
                )

        c_str.text_input(
            "Strength (optional)",
            value=card.get("strength", ""),
            placeholder="e.g. 500 mg",
            key=f"card_str_{idx}",
            on_change=sync_cards_to_regimen,
        )
        fmt = c_fmt.radio(
            "Clock format",
            ["12h (AM/PM)", "24h"],
            horizontal=True,
            key=f"card_fmt_{idx}",
            on_change=sync_cards_to_regimen,
        )

        card_times = card.get("times", ["08:00"])
        first_t = card_times[0] if card_times else "08:00"
        valid_t = bool(TIME_RE.match(first_t))
        h24, m24 = map(int, first_t.split(":")) if valid_t else (8, 0)
        if fmt == "12h (AM/PM)":
            tc1, tc2, tc3 = st.columns([1, 1, 1.2])
            tc1.number_input("Hour (00-23)", min_value=1, max_value=12, value=(h24 % 12) or 12, step=1, key=f"card_h12_{idx}", on_change=sync_cards_to_regimen)
            tc2.number_input("Minute (00-59)", min_value=0, max_value=59, value=m24, step=5, key=f"card_min_{idx}", on_change=sync_cards_to_regimen)
            tc3.radio("AM / PM", ["AM", "PM"], index=1 if h24 >= 12 else 0, horizontal=True, key=f"card_ampm_{idx}", on_change=sync_cards_to_regimen)
        else:
            tc1, tc2 = st.columns([1, 1])
            tc1.number_input("Hour (00–23)", min_value=0, max_value=23, value=h24, step=1, key=f"card_h24_{idx}", on_change=sync_cards_to_regimen)
            tc2.number_input("Minute (00–59)", min_value=0, max_value=59, value=m24, step=5, key=f"card_m24_{idx}", on_change=sync_cards_to_regimen)

        norm_name = card.get("name", "").strip().lower()
        if not norm_name:
            st.error("Please enter a medicine name.")
        elif norm_name in seen_names:
            st.warning(f"Duplicate medicine detected (`{card.get('name', '').strip()}`). Please verify whether taking both is intentional.")
        else:
            seen_names[norm_name] = idx

st.button("+ Add Medicine", on_click=add_medicine_card)

with st.expander("View or edit raw regimen list (name @ 24-hour HH:MM)"):
    st.text_area("One per line:  name @ dose times (24-hour)", height=95, key="regimen_text")

meds, regimen_errors = parse_regimen(st.session_state["regimen_text"])
for err in regimen_errors:
    st.error(err)
meds = confirm_ambiguous(pipe, meds, st)

review = pipe.review_regimen(meds) if meds else None
missing_times = [m["query"] for m in meds if not m.get("times")]

if review:
    for m in review["not_found"]:
        hint = f" Possible suggestion: {', '.join(m['suggestions'])}." if m.get("suggestions") else ""
        st.warning(
            f"We couldn't identify '{m['query']}'. Pick a suggestion from the dropdown above or check the spelling.{hint} "
            "Unrecognised medicines have NOT been checked - correct or remove it to proceed."
        )
    if review["needs_confirmation"]:
        st.warning("Some medicines need your choice from the dropdown above before proceeding.")

for q in missing_times:
    st.error(f"Please add an intake time for '{q}'.")
if st.session_state.get("active_meds") != meds:
    st.session_state["analysis_ready"] = False
    st.session_state.pop("active_meds", None)
    st.session_state.pop("active_review", None)
can_proceed = bool(
    review
    and not regimen_errors
    and not missing_times
    and not review["not_found"]
    and not review["needs_confirmation"]
    and any(m["status"] == "matched" for m in review["medications"])
)

if can_proceed:
    if st.button("Check My Medicines", type="primary", key="check_meds_btn"):
        st.session_state["analysis_ready"] = True
        st.session_state["active_review"] = review
        st.session_state["active_meds"] = meds
elif not meds and not regimen_errors:
    st.error("Please enter at least one valid medicine with an intake time.")

st.divider()

# SECTION 2: MEDICINE CHECK
st.header("Medicine check")
if st.session_state.get("analysis_ready") and st.session_state.get("active_review"):
    show_review(st.session_state["active_review"], pipe, st.session_state["active_meds"])
elif review:
    st.info("Click **Check My Medicines** above to fetch and display your full medicine review.")
    show_review(review, pipe, meds)
else:
    st.info("Add a medicine above and click **Check My Medicines** to view your review.")

st.divider()

# SECTION 3: CAN I EAT THIS NOW?
st.header("Can I eat this now?")
st.caption("Select your food, how you're having it, and when.")
c1, c2, c3 = st.columns(3)
food = c1.selectbox("What are you having?", food_names(), key="food")
slot = c2.radio(
    "How are you having it?",
    ["meal", "snack"],
    horizontal=True,
    key="slot",
    help="Meal: combination of foods eaten together. Snack: standalone item.",
)
eat_time = c3.time_input("When are you having it?", value=pd.Timestamp("08:30").time(), key="eat_time", step=300)
if st.button("Check Compatibility", type="primary", key="eat_btn"):
    active_meds = st.session_state.get("active_meds") or meds
    if not active_meds:
        st.error("Please add at least one valid medicine above first.")
    else:
        t_str = eat_time.strftime("%H:%M")
        show_verdict(pipe.can_i_eat(active_meds, food, t_str, slot), pipe, active_meds, t_str, slot, food)

st.divider()

# SECTION 4: MEAL CARBON FOOTPRINT
st.header("Meal carbon footprint")
st.caption("Enter foods and weights in grams (Food, Grams).")
meal_text = st.text_area("Meal items (Food, Grams)", value=DEFAULT_MEAL, height=130, key="meal_text")
with st.expander("Explore the supported raw food commodities"):
    st.write(", ".join(sorted(emission_names())))
if st.button("Calculate Footprint", type="primary", key="co2_btn"):
    items, item_errors = parse_items(meal_text)
    for err in item_errors:
        st.error(err)
    if items:
        show_emissions(pipe.emissions.evaluate(items))
st.caption(
    "This estimate represents the greenhouse gas emissions associated with the supported food emission factors "
    "and their defined system boundaries (global averages per kg of raw commodity, not recipes)."
)

st.divider()

# SECTION 5: PACKAGING & DISPOSAL
st.header("Packaging & disposal")
summary_review = st.session_state.get("active_review") or review
if summary_review:
    show_packaging_and_summary(summary_review, pipe)
else:
    st.info("Add a medicine above to view packaging and disposal guidance.")

st.divider()

with st.expander("About, data and limits"):
    st.markdown(
        "- Interactions come from a **subset** of DDInter 2.0 (ATC classes A, B, H): "
        "*no result does not mean safe*.\n"
        "- Brand names come from an open Indian medicine dataset; timing rules are hand-curated from "
        "drug labels, each with a source link and a verification status.\n"
        "- Emission factors: Our World in Data / Poore & Nemecek (2018).\n"
        "- Built with AI assistance. See the README for licences and credits."
    )

