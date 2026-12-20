import datetime as dt
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")


def texts(elements) -> str:
    return " ".join(e.value for e in elements)


def avoid_calcium_at_7() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_area(key="regimen_text").set_value("Ciplox 500 @ 08:00, 20:00").run()
    at.selectbox(key="food").select("Calcium Tablet")
    at.time_input(key="eat_time").set_value(dt.time(7, 0))
    at.button(key="eat_btn").click().run()
    return at


def test_swaps_only_claim_a_footprint_where_data_exists():
    at = avoid_calcium_at_7()
    assert not at.exception and "AVOID" in texts(at.error)
    info = texts(at.info)
    assert "lowest estimated footprint" in info and "kg CO₂e" in info
    assert "Cow Milk" in info and "Steamed Basmati Rice" in info      # the only two foods with data
    assert "lower-footprint" not in info                              # the old, unfounded claim


def test_swaps_never_list_supplements():
    info = texts(avoid_calcium_at_7().info)
    for name in ("Tablet", "Supplement", "Antacid"):
        assert name not in info.split("estimated footprint")[-1]


def test_leftover_medicine_advice_is_shown():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert "Leftover or expired tablets?" in texts(at.warning)
    assert "flush" in texts(at.warning).lower()


def test_emission_keys_exist_in_the_emission_table():
    keys = pd.read_csv(ROOT / "data" / "foods.csv")["emission_key"].dropna().astype(str).str.strip().str.lower()
    known = set(pd.read_csv(ROOT / "data_clean" / "emission_factors.csv")["entity_key"].str.lower())
    assert set(keys[keys != ""]) <= known
