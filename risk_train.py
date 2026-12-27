"""Module 2, step 2: train, choose and test the model for "is this person's eGFR below 60?".

Trained on 2013-2016, tested once on 2017-2020 and once on 2021-2023 (later people, never seen)."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler

from .risk_data import FEATURES, ROOT, load

MODEL, REPORT = ROOT / "models" / "low_egfr.joblib", ROOT / "reports" / "ml_metrics.json"
TRAIN, TESTS = ["2013-2014", "2015-2016"], ["2017-2020", "2021-2023"]


def candidates():
    age_curve = lambda: make_pipeline(SplineTransformer(n_knots=4, degree=3, include_bias=False), StandardScaler())
    others = [f for f in FEATURES if f != "age"]
    fill = lambda: SimpleImputer(strategy="median")
    return {
        "Age only": make_pipeline(ColumnTransformer([("age", age_curve(), ["age"])]), LogisticRegression(max_iter=2000)),
        "Logistic regression": make_pipeline(
            ColumnTransformer([("age", age_curve(), ["age"]), ("rest", make_pipeline(fill(), StandardScaler()), others)]),
            LogisticRegression(max_iter=2000)),
        "Random forest": make_pipeline(fill(), RandomForestClassifier(400, min_samples_leaf=15, n_jobs=-1, random_state=0)),
        "Gradient boosting": HistGradientBoostingClassifier(
            learning_rate=0.04, max_iter=150, max_leaf_nodes=8, min_samples_leaf=40, l2_regularization=1.0, random_state=0),
    }


def bootstrap_ci(y, p, metric, n=500):
    rng, y, p = np.random.default_rng(0), np.asarray(y), np.asarray(p)
    draws = [metric(y[i], p[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return [round(float(q), 3) for q in np.percentile(draws, [2.5, 97.5])]


def score(y, p, weight=None):
    out = {"n": int(len(y)), "positives": int(y.sum()), "auc": roc_auc_score(y, p),
           "average_precision": average_precision_score(y, p), "brier": brier_score_loss(y, p),
           "mean_predicted": float(np.mean(p)), "observed": float(y.mean())}
    if weight is not None:
        out["auc_survey_weighted"] = roc_auc_score(y, p, sample_weight=weight)
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in out.items()} | {"auc_ci95": bootstrap_ci(y, p, roc_auc_score)}


def net_benefit(y, p, t):
    """Decision-curve analysis: useful tests minus wasted tests, weighted by the threshold."""
    flag = p >= t
    return float(((flag & (y == 1)).sum() - (flag & (y == 0)).sum() * t / (1 - t)) / len(y))


def main():
    df = load()
    train = df[df.cycle.isin(TRAIN)]
    X, y = train[FEATURES], train.low_egfr
    report = {"target": "eGFR below 60 mL/min/1.73 m2", "features": FEATURES, "train_cycles": TRAIN,
              "train_n": len(train), "train_positives": int(y.sum()), "cross_validation": {}, "test": {}}

    folds, models = StratifiedKFold(5, shuffle=True, random_state=0), candidates()
    for name, m in models.items():
        r = cross_validate(m, X, y, cv=folds, scoring=["roc_auc", "neg_brier_score"])
        report["cross_validation"][name] = {
            "auc": round(r["test_roc_auc"].mean(), 4), "auc_se": round(r["test_roc_auc"].std(ddof=1) / 5**0.5, 4),
            "brier": round(-r["test_neg_brier_score"].mean(), 4)}
        m.fit(X, y)

    # One-standard-error rule: the simplest full model that is as good as the best one.
    cv = {k: v for k, v in report["cross_validation"].items() if k != "Age only"}
    best = max(cv, key=lambda k: cv[k]["auc"])
    order = ["Logistic regression", "Random forest", "Gradient boosting"]
    chosen = next(k for k in order if cv[k]["auc"] >= cv[best]["auc"] - cv[best]["auc_se"])
    report["best_cv"], report["chosen"] = best, chosen
    model = models[chosen]

    for cycle in TESTS:
        t = df[df.cycle == cycle]
        yt, preds = t.low_egfr, {k: m.predict_proba(t[FEATURES])[:, 1] for k, m in models.items()}
        p = preds[chosen]
        rng, diff = np.random.default_rng(1), []
        for _ in range(500):
            i = rng.integers(0, len(yt), len(yt))
            diff.append(roc_auc_score(yt.values[i], p[i]) - roc_auc_score(yt.values[i], preds["Age only"][i]))
        fpr, tpr, _ = roc_curve(yt, p)
        keep = np.linspace(0, len(fpr) - 1, 120).astype(int)
        obs, pred = calibration_curve(yt, p, n_bins=10, strategy="quantile")
        groups = {"Women": t.female == 1, "Men": t.female == 0, "Age 18-49": t.age < 50,
                  "Age 50-64": t.age.between(50, 64), "Age 65+": t.age >= 65}
        groups |= {e: t.ethnicity == e for e in ["White", "Black", "Asian", "Mexican American", "Other Hispanic"]}
        report["test"][cycle] = {
            "models": {k: score(yt, v, t.survey_weight) for k, v in preds.items()},
            "gain_over_age_only": {"auc": round(float(np.mean(diff)), 4), "ci95": np.percentile(diff, [2.5, 97.5]).round(4).tolist()},
            "roc": {"fpr": fpr[keep].round(4).tolist(), "tpr": tpr[keep].round(4).tolist()},
            "calibration": {"predicted": pred.round(4).tolist(), "observed": obs.round(4).tolist()},
            "subgroups": {g: score(yt[m], p[m.values]) for g, m in groups.items() if yt[m].sum() >= 10},
            "decision_curve": [{"threshold": th, "model": round(net_benefit(yt, p, th), 5),
                                "age_only": round(net_benefit(yt, preds["Age only"], th), 5),
                                "test_everyone": round(net_benefit(yt, np.ones(len(yt)), th), 5)}
                               for th in [.02, .05, .08, .1, .15, .2, .25, .3, .4]],
        }

    t = df[df.cycle == TESTS[0]]
    imp = permutation_importance(model, t[FEATURES], t.low_egfr, scoring="roc_auc", n_repeats=10, random_state=0, n_jobs=-1)
    report["importance"] = dict(sorted(zip(FEATURES, imp.importances_mean.round(4).tolist()), key=lambda kv: -kv[1]))

    joblib.dump({"model": model, "name": chosen, "features": FEATURES,
                 "reference": X.median().to_dict(), "train_risk": np.sort(model.predict_proba(X)[:, 1])[::20]}, MODEL, compress=3)
    REPORT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ["cross_validation", "best_cv", "chosen", "importance"]}, indent=1))
    for c, t in r["test"].items():
        print(c, {k: (v["auc"], v["auc_ci95"], v["auc_survey_weighted"], v["brier"], v["average_precision"]) for k, v in t["models"].items()})
        print("  gain", t["gain_over_age_only"], {g: (s["auc"], s["n"]) for g, s in t["subgroups"].items()})
        print("  calib", list(zip(t["calibration"]["predicted"], t["calibration"]["observed"])))
