"""The rule engine: formulas, thresholds, unknowns, contradictions, and the soundness of "settled"."""
import random

import pytest

from tacet import symbolic
from tacet.risk_data import ckd_epi_2021

WOMAN = {"age": 71, "sex": "female", "weight": 68, "otc_nsaid": "no"}


def assess(facts, *drugs):
    return symbolic.assess({"id": "t", "facts": facts, "drugs": list(drugs)})


def verdict(result, drug):
    d = next(d for d in result["drugs"] if d["drug"] == drug)
    return d["verdict"], d["settled"]


@pytest.mark.parametrize("egfr,expected", [(29, "contraindicated"), (30, "adjust"), (44, "adjust"), (45, "none")])
def test_metformin_thresholds(egfr, expected):
    assert verdict(assess({**WOMAN, "egfr": egfr}, "metformin"), "metformin") == (expected, True)


def test_prolog_and_python_compute_the_same_egfr():
    levels = [0.5, 0.7, 0.9, 1.3, 2.4, 6.0]
    for sex in ("female", "male"):
        points = symbolic.sweep({"id": "t", "facts": {"age": 60, "sex": sex, "weight": 70}, "drugs": []}, levels)
        assert [p["egfr"] for p in points] == [round(float(ckd_epi_2021(c, 60, sex == "female"))) for c in levels]


def test_cockcroft_gault():
    # (140 - 60) * 72 / (72 * 1.0) = 80 for a man, 68 for a woman
    get = lambda sex: symbolic.sweep({"id": "t", "facts": {"age": 60, "sex": sex, "weight": 72}, "drugs": []}, [1.0])[0]["crcl"]
    assert (get("male"), get("female")) == (80, 68)


def test_missing_creatinine_is_unknown_and_asked_for():
    r = assess(WOMAN, "metformin")
    assert verdict(r, "metformin") == ("none", False)
    assert r["questions"][0]["fact"] == "creatinine"


def test_contradiction_is_not_resolved_silently():
    r = assess({**WOMAN, "egfr": 95, "creatinine": 3.0}, "metformin")
    assert r["contradictions"] and verdict(r, "metformin") == ("none", False)
    assert (r["questions"][0]["fact"], r["questions"][0]["reason"]) == ("egfr", "conflict")


def test_disagreeing_readings_still_decide_when_they_agree_on_the_rule():
    assert verdict(assess({**WOMAN, "egfr": [12, 24]}, "metformin"), "metformin") == ("contraindicated", True)


def test_wrong_unit_is_quarantined():
    r = assess({**WOMAN, "creatinine": 150}, "metformin")
    assert "umol/L" in r["contradictions"][0]["text"] and verdict(r, "metformin")[1] is False


def test_triple_whammy_needs_three_different_drugs():
    ids = lambda r: {f["id"] for f in r["findings"] if f["truth"] is True}
    assert "triple_whammy" in ids(assess(WOMAN, "ibuprofen", "lisinopril", "furosemide"))
    assert "triple_whammy" not in ids(assess(WOMAN, "ibuprofen", "lisinopril"))
    assert "triple_whammy" in ids(assess({**WOMAN, "otc_nsaid": "yes"}, "lisinopril", "furosemide"))


@pytest.mark.parametrize("sex", ["female", "male"])
def test_verdicts_never_soften_as_kidneys_get_worse(sex):
    """Found by looking at a screenshot: spironolactone once went from "adjust" back to "monitor" below an eGFR of 30."""
    drugs = [d["drug"] for d in symbolic.knowledge_base()["drugs"]]
    levels = [round(0.4 * 1.05 ** i, 2) for i in range(70)]
    points = symbolic.sweep({"id": "t", "facts": {"age": 60, "sex": sex, "weight": 70, "otc_nsaid": "no", "potassium": 4.5, "pregnant": "no"}, "drugs": drugs}, levels)
    for drug in drugs:
        path = [next(d["severity"] for d in p["drugs"] if d["drug"] == drug) for p in points]
        assert path == sorted(path), (drug, path)
    # Alone, each drug must also behave: with every drug together, interactions could mask a dip.
    for drug in drugs:
        path = [p["drugs"][0]["severity"] for p in symbolic.sweep({"id": "t", "facts": {"age": 60, "sex": sex, "weight": 70, "otc_nsaid": "no", "potassium": 4.5, "pregnant": "no"}, "drugs": [drug]}, levels[::3])]
        assert path == sorted(path), (drug, path)


def test_scope_and_unknown_drugs():
    assert assess({"age": 9, "sex": "male"}, "metformin")["scope"] == "under_18"
    assert assess(WOMAN, "metformin", "aspirin")["unrecognised"] == ["aspirin"]


def test_tension_is_reported():
    r = assess({**WOMAN, "egfr": 25, "heart_failure": "no"}, "empagliflozin")
    assert r["tensions"][0]["drug"] == "empagliflozin"


def test_settled_verdicts_never_change_when_facts_arrive():
    """Soundness, on 400 random patients: hide facts, and compare with the full record.
    A settled verdict must stay the same. An open one must land between its floor and its ceiling."""
    rng = random.Random(3)
    drugs = [d["drug"] for d in symbolic.knowledge_base()["drugs"]]
    full, partial = [], []
    for i in range(400):
        facts = {"age": rng.randint(18, 95), "sex": rng.choice(["female", "male"]), "weight": rng.randint(45, 120),
                 "creatinine": round(rng.uniform(0.5, 6), 2), "potassium": round(rng.uniform(3, 6.5), 1),
                 "otc_nsaid": rng.choice(["yes", "no"]), "diabetes": rng.choice(["yes", "no"]), "heart_failure": rng.choice(["yes", "no"]), "dialysis": "no"}
        if facts["sex"] == "female" and facts["age"] <= 55:
            facts["pregnant"] = rng.choice(["yes", "no"])
        mine = rng.sample(drugs, rng.randint(1, 6))
        hidden = set(rng.sample(sorted(facts), rng.randint(1, 5))) - {"dialysis"}
        full.append({"id": str(i), "facts": facts, "drugs": mine})
        partial.append({"id": str(i), "facts": {k: v for k, v in facts.items() if k not in hidden}, "drugs": mine})
    opened = 0
    for before, after in zip(symbolic.assess_many(partial), symbolic.assess_many(full)):
        for b, a in zip(before["drugs"], after["drugs"]):
            assert a["settled"], a
            assert b["severity"] <= a["severity"] <= b["ceiling"], (before["id"], b, a)
            opened += not b["settled"]
    assert opened > 200  # the test really exercised unknowns
