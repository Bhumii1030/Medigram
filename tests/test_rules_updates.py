from pathlib import Path

import pandas as pd
import pytest

from src.rules import RuleEngine

DATA = Path(__file__).resolve().parents[1] / "data"
CIPRO = {"ciprofloxacin": ["08:00", "20:00"]}
IRON = {"iron": ["08:00"]}


@pytest.fixture(scope="module")
def eng():
    return RuleEngine(DATA / "rules.csv", DATA / "foods.csv")


def test_fortified_juice_ok_in_a_meal_flagged_alone(eng):      # same label sentence as dairy
    assert eng.can_i_eat("fortified juice", "08:30", CIPRO, "meal")["verdict"] == "SAFE"
    assert eng.can_i_eat("fortified juice", "08:30", CIPRO, "snack")["verdict"] == "AVOID"


def test_tea_is_plain_tea_not_milk_tea(eng):
    assert eng.can_i_eat("tea", "07:30", IRON)["food"] == "Plain Tea"
    assert eng.can_i_eat("tea", "07:30", IRON)["verdict"] == "SAFE"          # R005 is advisory
    assert eng.can_i_eat("chai", "07:30", IRON)["verdict"] == "AVOID"        # milk tea carries the dairy tag


def test_iron_after_milk_is_one_directional(eng):
    r = eng.can_i_eat("milk", "07:00", IRON, "snack")                        # 1 h before the iron dose
    assert r["verdict"] == "AVOID" and r["wait_until"] == "08:01"
    assert eng.can_i_eat("milk", "06:00", IRON, "snack")["verdict"] == "SAFE"   # exactly 2 h before
    assert eng.can_i_eat("milk", "08:30", IRON, "snack")["verdict"] == "SAFE"   # after the dose: not restricted


@pytest.mark.parametrize("item", ["zinc", "magnesium", "multivitamin"])
def test_other_cation_products_block_cipro(eng, item):
    r = eng.can_i_eat(item, "07:00", CIPRO)
    assert r["verdict"] == "AVOID" and "R001" in [c["rule_id"] for c in r["conflicts"]]


def test_supplements_have_no_made_up_co2e():
    f = pd.read_csv(DATA / "foods.csv").set_index("food_id")
    assert f.loc[["F001", "F002", "F003"], "co2e_per_serving"].isna().all()
