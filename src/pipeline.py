from __future__ import annotations

import json
from pathlib import Path

from src.ddi_engine import DDIEngine
from src.emissions import EmissionCalculator
from src.resolver import BrandResolver
from src.rules import RuleEngine

ROOT = Path(__file__).resolve().parents[1]   # works from any working directory


# ingredient group -> the matching item in data/foods.csv, used to check spacing between medicines
SPACING_ITEMS = {"iron": "Iron Supplement", "calcium": "Calcium Tablet",
                 "antacid": "Antacid Suspension", "zinc": "Zinc Supplement"}


class RxPlatePipeline:
    def __init__(self, base_dir: str | Path | None = None) -> None:
        base = Path(base_dir) if base_dir else ROOT
        self.resolver = BrandResolver(base / "data_clean" / "brand_aliases.csv")
        self.ddi = DDIEngine(base / "data_clean" / "ddi_pairs.csv")
        self.emissions = EmissionCalculator(base / "data_clean" / "emission_factors.csv")
        self.rules = RuleEngine(base / "data" / "rules.csv", base / "data" / "foods.csv")

    def review_regimen(self, meds: list[dict]) -> dict:
        """meds: [{"query": "Ciplox 500", "times": ["08:00", "20:00"]}, ...]"""
        resolved = []
        for m in meds:
            r = self.resolver.resolve(m["query"])
            r["times"] = m.get("times", [])
            resolved.append(r)

        matched = [r for r in resolved if r["status"] == "matched"]
        regimen: dict[str, list[str]] = {}
        for r in matched:
            for c in r["components"]:
                regimen[c] = sorted(set(regimen.get(c, [])) | set(r["times"]))

        clashes = []
        for r in matched:
            for comp in r["components"]:
                item = SPACING_ITEMS.get(comp)
                if not item:
                    continue
                others = {d: t for d, t in regimen.items() if d not in r["components"] and t}
                for t in r["times"]:
                    res = self.rules.can_i_eat(item, t, others, "meal")
                    if res["verdict"] == "AVOID":
                        clashes.append({"medicine": r["query"], "time": t, "clear_from": res.get("wait_until"),
                                        "conflicts": res["conflicts"]})

        ddi = self.ddi.evaluate_medications(matched)
        if len(matched) < len(resolved):
            ddi["summary"] += " Some medicines were NOT checked."

        return {
            "spacing_clashes": clashes,
            "medications": resolved,
            "regimen": regimen,
            "needs_confirmation": [r for r in resolved if r["status"] == "ambiguous"],
            "not_found": [r for r in resolved if r["status"] == "not_found"],
            "uncovered_components": sorted(c for c in regimen
                                            if c not in self.rules.covered_drugs and c not in SPACING_ITEMS),
            "ddi": ddi,
            "with_food_notes": self.rules.with_food_notes(regimen),
        }

    def can_i_eat(self, meds: list[dict], food_name: str, eat_time: str, slot_type: str = "meal") -> dict:
        review = self.review_regimen(meds)
        regimen = review["regimen"]

        # no dose time = no window = would silently say "safe". Refuse instead.
        missing = [d for d in regimen if d in self.rules.covered_drugs and not regimen[d]]
        if missing:
            return {"verdict": "NEEDS_DOSE_TIMES", "drugs": missing}

        result = self.rules.can_i_eat(food_name, eat_time, regimen, slot_type)
        # Never answer SAFE when something the patient takes was not checked.
        unchecked = []
        skipped = [r["query"] for r in review["needs_confirmation"] + review["not_found"]]
        if skipped:
            unchecked.append("Not recognised or not confirmed: " + ", ".join(skipped) + ".")
        if not any(d in self.rules.covered_drugs for d in regimen):
            unchecked.append("None of your recognised medicines has a timing rule on file.")
        result["complete"] = not skipped
        if result["verdict"] == "SAFE" and unchecked:
            result["verdict"] = "CANNOT_CHECK"
            result["unchecked"] = unchecked
        elif skipped:
            result["warning"] = "Some medicines were not recognised/confirmed; rules for them were NOT checked."
        if review["uncovered_components"]:
            result["no_rules_on_file_for"] = review["uncovered_components"]
        return result


if __name__ == "__main__":
    p = RxPlatePipeline()
    print(json.dumps(p.can_i_eat([{"query": "Ciplox 500", "times": ["08:00", "20:00"]}],
                                 "calcium tablet", "07:00"), indent=2))
