import tomllib
from pathlib import Path

import pytest

from src.pipeline import SPACING_ITEMS, RxPlatePipeline

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def p():
    return RxPlatePipeline()


def meds(*pairs):
    return [{"query": q, "times": [t]} for q, t in pairs]


@pytest.mark.parametrize("name", ["Cipolx 500", "Glycomet", "Pan 40"])
def test_unrecognised_medicine_is_never_reported_safe(p, name):
    r = p.can_i_eat(meds((name, "08:00")), "calcium tablet", "08:30")
    assert r["verdict"] == "CANNOT_CHECK" and r["unchecked"]


def test_one_unknown_medicine_blocks_a_safe_answer_but_not_an_avoid(p):
    both = meds(("Ciplox 500 Tablet", "08:00"), ("Cipolx 500", "09:00"))
    assert p.can_i_eat(both, "calcium tablet", "12:00")["verdict"] == "CANNOT_CHECK"
    assert p.can_i_eat(both, "calcium tablet", "07:00")["verdict"] == "AVOID"


@pytest.mark.parametrize("product,group", [("Shelcal 500", "calcium"), ("Digene", "antacid"),
                                           ("Gelusil", "antacid"), ("Orofer XT", "iron")])
def test_common_interfering_products_are_recognised(p, product, group):
    assert p.resolver.resolve(product)["components"] == [group]


@pytest.mark.parametrize("a,b", [(("Ciplox 500 Tablet", "08:00"), ("Orofer XT", "08:30")),
                                 (("Ciplox 500 Tablet", "08:00"), ("Shelcal 500", "07:00")),
                                 (("Thyronorm 50mcg", "07:00"), ("ferrous sulfate", "07:15"))])
def test_medicines_taken_too_close_are_flagged(p, a, b):
    assert p.review_regimen(meds(a, b))["spacing_clashes"]


def test_well_spaced_medicines_are_not_flagged(p):
    assert not p.review_regimen(meds(("Ciplox 500 Tablet", "08:00"), ("Shelcal 500", "14:00")))["spacing_clashes"]


def test_every_spacing_item_exists_in_foods(p):
    for item in SPACING_ITEMS.values():
        assert p.rules.resolve_food(item)["status"] == "matched", item


def test_theme_config_parses():
    tomllib.loads((ROOT / ".streamlit" / "config.toml").read_bytes().decode("utf-8"))
