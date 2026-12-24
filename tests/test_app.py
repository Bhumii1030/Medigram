import datetime as dt
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def fresh() -> AppTest:
    return AppTest.from_file(APP, default_timeout=30).run()


def texts(elements) -> str:
    return " ".join(e.value for e in elements)


def test_loads_without_errors_and_shows_disclaimer():
    at = fresh()
    assert not at.exception
    assert "not medical advice" in texts(at.warning)
    assert [h.value for h in at.header] == ["Medicine check", "Can I eat this now?", "Meal carbon footprint", "Packaging & disposal"]


def test_avoid_card_shows_wait_until_and_source():
    at = fresh()
    at.selectbox(key="food").select("Calcium Tablet")
    at.time_input(key="eat_time").set_value(dt.time(7, 0))
    at.button(key="eat_btn").click().run()
    assert not at.exception
    # cipro window ends 10:00, but levothyroxine at 07:00 needs 4 h from calcium -> 11:00
    assert "AVOID" in texts(at.error) and "10:00" in texts(at.error)
    assert "dailymed.nlm.nih.gov" in texts(at.markdown)          # clinical source link shown


def test_safe_card():
    at = fresh()
    at.selectbox(key="food").select("Calcium Tablet")
    at.time_input(key="eat_time").set_value(dt.time(12, 0))
    at.button(key="eat_btn").click().run()
    assert "SAFE" in texts(at.success)


def test_dairy_alone_vs_with_a_meal():
    at = fresh()
    at.selectbox(key="food").select("Cow Milk (1 glass)")
    at.time_input(key="eat_time").set_value(dt.time(8, 30))
    at.radio(key="slot").set_value("snack")
    at.button(key="eat_btn").click().run()
    assert "AVOID" in texts(at.error)
    at.radio(key="slot").set_value("meal")
    at.button(key="eat_btn").click().run()
    assert "SAFE" in texts(at.success)


def test_ambiguous_brand_shows_dropdown_and_resolves_after_choice():
    at = fresh()
    at.text_area(key="regimen_text").set_value("Glycomet @ 08:00").run()
    pick = [s for s in at.selectbox if "matches several products" in s.label][0]
    assert "matches several products" in pick.label
    assert "need your choice" in texts(at.warning)
    pick.select(pick.options[1]).run()
    assert "need your choice" not in texts(at.warning)
    assert not at.exception


def test_bad_time_is_rejected():
    at = fresh()
    at.text_area(key="regimen_text").set_value("Ciplox 500 @ 8am").run()
    assert "invalid time" in texts(at.error)


def test_missing_dose_times_refuse_to_answer():
    at = fresh()
    at.text_area(key="regimen_text").set_value("Ciplox 500").run()
    at.button(key="eat_btn").click().run()
    assert "Add dose times" in texts(at.warning)


def test_carbon_total_uses_grams():
    at = fresh()
    at.text_area(key="meal_text").set_value("Rice, 150\nMilk, 200")
    at.button(key="co2_btn").click().run()
    assert not at.exception
    assert at.metric[0].value.startswith("1.29")                 # 0.15*4.45 + 0.2*3.15


def test_bad_meal_line_is_reported():
    at = fresh()
    at.text_area(key="meal_text").set_value("Rice 150")
    at.button(key="co2_btn").click().run()
    assert "food, grams" in texts(at.error)
