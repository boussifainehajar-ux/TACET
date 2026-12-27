import json

import numpy as np

from tacet.risk import risk, risk_many
from tacet.risk_data import FEATURES, ROOT, load
from sklearn.metrics import roc_auc_score


def test_saved_model_reproduces_the_reported_auc():
    report = json.loads((ROOT / "reports" / "ml_metrics.json").read_text())
    d = load()
    for cycle, r in report["test"].items():
        t = d[d.cycle == cycle]
        auc = roc_auc_score(t.low_egfr, risk_many(t[FEATURES].to_dict("records")))
        assert abs(auc - r["models"][report["chosen"]]["auc"]) < 1e-3


def test_train_and_test_people_do_not_overlap():
    d = load()
    assert d.index.is_unique


def test_explanation_adds_up_to_the_prediction():
    values = {"age": 74, "female": 1, "bmi": 31, "waist": 104, "sbp": 160, "dbp": 70, "hypertension": 1, "diabetes": 1,
              "cholesterol": 1, "heart_failure": 0, "heart_disease": 0, "stroke": 1, "smoker": 0}
    from tacet.risk import bundle, frame
    b, r = bundle(), risk(values)
    base = b["model"].decision_function(frame([b["reference"]]))[0]
    total = base + sum(c["log_odds"] for c in r["contributions"])
    assert np.isclose(1 / (1 + np.exp(-total)), r["probability"], atol=0.002)


def test_missing_inputs():
    assert risk({"age": 60})["available"] and "Waist" in risk({"age": 60})["not_provided"]
    assert not risk({"age": None})["available"]
