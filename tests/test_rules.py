"""Boundary tests for the food/dose timing rules. Uses data/rules.csv and data/foods.csv only."""
from pathlib import Path

import pytest

from src.rules import RuleEngine, _format_hhmm

DATA = Path(__file__).resolve().parents[1] / "data"
CIPRO = {"ciprofloxacin": ["08:00", "20:00"]}
LEVO = {"levothyroxine": ["07:00"]}


@pytest.fixture(scope="module")
def eng():
    return RuleEngine(DATA / "rules.csv", DATA / "foods.csv")


# Label: ciprofloxacin >= 2 h BEFORE or >= 6 h AFTER a calcium/iron/zinc/antacid product
# => product is forbidden from 6 h before a dose up to 2 h after it.
@pytest.mark.parametrize("t,verdict,wait", [
    ("04:00", "AVOID", "10:00"),   # 4 h before the 08:00 dose (needs 6)  <- old code said SAFE
    ("07:00", "AVOID", "10:00"),
    ("09:00", "AVOID", "10:00"),
    ("10:00", "SAFE", None),       # exactly 2 h after the dose: allowed  <- old code said AVOID
    ("12:00", "SAFE", None),       # <- old code said AVOID
    ("14:00", "SAFE", None),       # exactly 6 h before the 20:00 dose: allowed
    ("14:01", "AVOID", "22:00"),
    ("15:00", "AVOID", "22:00"),   # <- old code said SAFE
])
def test_cipro_calcium_windows(eng, t, verdict, wait):
    r = eng.can_i_eat("calcium tablet", t, CIPRO)
    assert (r["verdict"], r["wait_until"]) == (verdict, wait)


def test_wraps_past_midnight(eng):
    r = eng.can_i_eat("calcium tablet", "23:00", {"ciprofloxacin": ["01:00"]})
    assert r["verdict"] == "AVOID" and r["wait_until"] == "03:00"


def test_dietary_calcium_in_a_meal_is_allowed_with_cipro(eng):
    # label: dairy WITH a meal is fine; only a calcium PRODUCT or dairy on its own is a problem
    assert eng.can_i_eat("paneer", "08:30", CIPRO, slot_type="meal")["verdict"] == "SAFE"
    assert eng.can_i_eat("milk", "08:30", CIPRO, slot_type="meal")["verdict"] == "SAFE"


def test_dairy_on_its_own_is_flagged(eng):
    r = eng.can_i_eat("milk", "08:30", CIPRO, slot_type="snack")
    assert r["verdict"] == "AVOID" and r["wait_until"] == "10:00"
    assert [c["rule_id"] for c in r["conflicts"]] == ["R006"]


def test_levothyroxine_empty_stomach_is_enforced(eng):
    assert eng.can_i_eat("idli", "07:30", LEVO)["verdict"] == "AVOID"
    r = eng.can_i_eat("idli", "08:00", LEVO)
    assert r["verdict"] == "SAFE"                               # exactly 60 min after: allowed
    assert eng.can_i_eat("idli", "07:30", LEVO)["wait_until"] == "08:00"


def test_unverified_hours_are_advisory_not_hard_blocks(eng):
    assert eng.can_i_eat("dal", "09:00", LEVO)["verdict"] == "SAFE"      # R008 is advisory now
    notes = {n["rule_id"] for n in eng.with_food_notes(LEVO)}
    assert "R008" in notes


@pytest.mark.parametrize("food,regimen", [
    ("calcium tablet", CIPRO), ("idli", LEVO), ("calcium tablet", LEVO),
    ("calcium tablet", {"ciprofloxacin": ["08:00"], "levothyroxine": ["07:00"]}),
])
def test_every_minute_verdict_and_wait_agree(eng, food, regimen):
    """For all 1440 minutes: a wait_until time must itself be SAFE; SAFE minutes have no wait."""
    for m in range(1440):
        t = f"{m // 60:02d}:{m % 60:02d}"
        r = eng.can_i_eat(food, t, regimen)
        if r["verdict"] == "SAFE":
            assert r["wait_until"] is None
        elif r["wait_until"] is not None:
            assert eng.can_i_eat(food, r["wait_until"], regimen)["verdict"] == "SAFE", (food, t)

