import pytest
from fastapi.testclient import TestClient

from tacet import symbolic
from tacet.api import app

client = TestClient(app)


def test_every_demo_case_runs():
    for case in client.get("/api/cases").json():
        r = client.post("/api/assess", json=case["record"])
        assert r.status_code == 200 and len(r.json()["drugs"]) == len(case["record"]["drugs"])


def test_estimate_disappears_once_the_value_is_known():
    base = {"facts": {"age": 71, "sex": "female"}, "drugs": ["metformin"]}
    assert client.post("/api/assess", json=base).json()["risk"]["available"]
    base["facts"]["creatinine"] = 1.0
    assert not client.post("/api/assess", json=base).json()["risk"]["available"]


@pytest.mark.parametrize("bad", [{"facts": {"age": -4}}, {"facts": {"sex": "x"}}, {"drugs": ["halt. rm(x)"]}, {"drugs": ["a b"] * 30}, {"facts": {"shell": 1}}])
def test_bad_input_is_refused(bad):
    assert client.post("/api/assess", json=bad).status_code == 422


def test_triage_never_leaks_the_answer_before_the_reveal():
    people = client.get("/api/triage").json()
    assert len(people) == 24 and not any({"egfr", "creatinine", "risk"} & set(p) for p in people)
    r = client.post("/api/triage", json={"picks": [0, 1, 2, 3, 4, 5]}).json()
    assert r["alerts"] == 6 and 0 <= r["you"] <= 6
    assert client.post("/api/triage", json={"picks": []}).status_code == 422


def test_missing_prolog_is_explained(monkeypatch):
    def gone():
        raise symbolic.PrologError("SWI-Prolog was not found.")
    monkeypatch.setattr(symbolic, "swipl_path", gone)
    r = client.post("/api/assess", json={"drugs": ["metformin"]})
    assert r.status_code == 503 and "SWI-Prolog" in r.json()["detail"]


@pytest.mark.parametrize("page", ["", "consult.html", "library.html", "triage.html", "results.html"])
def test_pages_are_served(page):
    assert "<main" in client.get(f"/{page}").text
