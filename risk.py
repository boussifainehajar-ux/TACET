"""Module 2, step 3: use the saved model. The result is a probability, never a fact."""
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from .risk_data import FEATURES, ROOT

LABELS = {"age": "Age", "female": "Sex", "bmi": "Body mass index", "waist": "Waist", "sbp": "Systolic pressure",
          "dbp": "Diastolic pressure", "hypertension": "Told: high blood pressure", "diabetes": "Told: diabetes",
          "cholesterol": "Told: high cholesterol", "heart_failure": "Told: heart failure",
          "heart_disease": "Told: heart disease", "stroke": "Told: stroke", "smoker": "Has smoked 100+ cigarettes"}


@lru_cache
def bundle():
    return joblib.load(ROOT / "models" / "low_egfr.joblib")


def frame(rows):
    return pd.DataFrame([{f: r.get(f) for f in FEATURES} for r in rows], columns=FEATURES).astype(float)


def risk_many(rows):
    return bundle()["model"].predict_proba(frame(rows))[:, 1]


def risk(values):
    """Probability that eGFR is below 60, with each input's effect compared to the typical (median) adult."""
    if values.get("age") is None:
        return {"available": False, "reason": "Age is needed before a risk can be estimated."}
    b = bundle()
    x, typical = frame([values]), frame([b["reference"]])
    p = float(b["model"].predict_proba(x)[0, 1])
    # The model is additive in log-odds, so swapping one input at a time gives exact contributions.
    base = b["model"].decision_function(typical)[0]
    swapped = pd.concat([typical] * len(FEATURES), ignore_index=True)
    given = [f for f in FEATURES if values.get(f) is not None]
    for i, f in enumerate(FEATURES):
        if f in given:
            swapped.loc[i, f] = x.loc[0, f]
    effects = b["model"].decision_function(swapped) - base
    contributions = [{"feature": f, "label": LABELS[f], "value": values[f], "log_odds": round(float(e), 3)}
                     for f, e in zip(FEATURES, effects) if f in given]
    ranked = np.searchsorted(b["train_risk"], p) / len(b["train_risk"])
    return {"available": True, "probability": round(p, 4), "percentile": round(float(ranked) * 100),
            "contributions": sorted(contributions, key=lambda c: -abs(c["log_odds"])),
            "not_provided": [LABELS[f] for f in FEATURES if f not in given], "model": b["name"]}
