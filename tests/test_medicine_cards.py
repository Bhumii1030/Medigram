from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def app(regimen):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    at.text_area(key="regimen_text").set_value(regimen).run()
    return at


def test_every_card_has_all_sections_and_a_source():
    d = pd.read_csv(ROOT / "data" / "medicine_cards.csv")
    assert set(d.ingredient) == {"ciprofloxacin", "metformin", "levothyroxine", "iron"}
    for _, g in d.groupby("ingredient"):
        assert set(g.section) == {"how", "urgent", "tell", "side", "missed"}
    assert d.source_url.str.startswith("https://medlineplus.gov/").all()


def test_card_appears_for_an_entered_medicine():
    at = app("Ciplox 500 Tablet @ 08:00")
    assert not at.exception
    assert any("Ciprofloxacin" in e.label for e in at.expander)
    assert any("Tendon pain" in e.value for e in at.error)


def test_no_card_for_unrecognised_medicine():
    at = app("Cipolx 500 @ 08:00")
    assert not any("warnings, side effects" in e.label for e in at.expander)


def test_missing_card_is_said_openly():
    at = app("Amaryl M 1mg Tablet PR @ 08:00")
    assert any("No safety card for glimepiride" in c.value for c in at.caption)
