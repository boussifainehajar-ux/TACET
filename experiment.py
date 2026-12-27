"""Does joining the modules help? A test on real people from NHANES 2017-2020 (never used for training).

1. Hide everyone's creatinine. Prolog says whose verdicts are open because of it.
2. Order those people for a blood test: at random, by age, by ML risk, by what Prolog could unlock, or by both.
3. Reveal the creatinine. A "hidden alert" is a verdict of adjust or worse that only now appears.
4. Count how many tests each order needs to find 80 % of the people with a hidden alert."""
import json

import numpy as np
import pandas as pd

from . import symbolic
from .risk import risk_many
from .risk_data import FEATURES, ROOT, load

NAMES = {"potassium chloride": "potassium_chloride", "sulfamethoxazole": "trimethoprim_sulfa"}


def patient(row, known, hide):
    facts = {"age": int(row.age), "sex": "female" if row.female else "male", "otc_nsaid": "no", "pregnant": "no"}
    if pd.notna(row.weight):
        facts["weight"] = round(row.weight, 1)
    if not hide:
        facts["creatinine"] = round(row.creatinine, 2)
    drugs = {NAMES.get(d, d) for d in str(row.drugs).split("|")} & known
    return {"id": str(row.Index), "facts": facts, "drugs": sorted(drugs)}


def tests_needed(order, hit, share=0.8):
    found = np.cumsum(hit[order]) / hit.sum()
    return int(np.searchsorted(found, share) + 1), found


def main():
    df = load()
    df = df[(df.cycle == "2017-2020") & df.drugs.notna()]
    known = {d["drug"] for d in symbolic.knowledge_base()["drugs"]}
    rows = [r for r in df.itertuples() if patient(r, known, True)["drugs"]]
    hidden = symbolic.assess_many([patient(r, known, True) for r in rows])
    shown = symbolic.assess_many([patient(r, known, False) for r in rows])

    gain = np.array([sum(q["gain"] for q in h["questions"] if q["fact"] == "creatinine") for h in hidden], float)
    alert = np.array([any(b["severity"] >= 2 and b["severity"] > a["severity"] for a, b in zip(h["drugs"], s["drugs"]))
                      for h, s in zip(hidden, shown)])
    # Sanity check on the logic: nobody whose verdicts were settled may get a new alert.
    assert not alert[gain == 0].any()

    use = gain > 0
    sub, gain, hit = df.loc[[r.Index for r in rows]][use], gain[use], alert[use]
    ml, rng = risk_many(sub[FEATURES].to_dict("records")), np.random.default_rng(0)
    orders = {"Age, oldest first": np.lexsort((rng.random(len(sub)), -sub.age.values)),
              "Rules only: largest possible change": np.lexsort((rng.random(len(sub)), -gain)),
              "ML only: highest risk": np.argsort(-ml),
              "Rules and ML: risk x possible change": np.argsort(-ml * gain)}
    chance = np.mean([tests_needed(rng.permutation(len(sub)), hit)[0] for _ in range(300)])

    def boot(order_scores, n=300):
        out = []
        for _ in range(n):
            i = rng.integers(0, len(sub), len(sub))
            out.append(tests_needed(np.argsort(-order_scores[i], kind="stable"), hit[i])[0] / len(sub))
        return [round(float(q), 3) for q in np.percentile(out, [2.5, 97.5])]

    scores = {"Age, oldest first": sub.age.values + rng.random(len(sub)) * .01, "Rules only: largest possible change": gain + rng.random(len(sub)) * .01,
              "ML only: highest risk": ml, "Rules and ML: risk x possible change": ml * gain}
    grid = np.linspace(0, len(sub) - 1, 80).astype(int)
    result = {"people_on_a_known_drug": len(rows), "verdict_already_settled": int((~use).sum()), "open_without_creatinine": len(sub),
              "hidden_alerts": int(hit.sum()), "random_tests_for_80pct": round(chance), "strategies": {}}
    for name, order in orders.items():
        n, found = tests_needed(order, hit)
        result["strategies"][name] = {"tests_for_80pct": n, "share_of_people": round(n / len(sub), 3), "ci95": boot(scores[name]),
                                      "curve": {"tested": ((grid + 1) / len(sub)).round(4).tolist(), "found": found[grid].round(4).tolist()}}

    low = df[df.low_egfr == 1]
    on_drug = low[low.index.isin([r.Index for r in rows])]
    w = on_drug.survey_weight * on_drug.told_kidney_disease.notna()
    result["awareness"] = {"low_egfr_on_known_drug": len(on_drug), "never_told_unweighted": round(float((on_drug.told_kidney_disease == 0).sum() / on_drug.told_kidney_disease.notna().sum()), 3),
                           "never_told_survey_weighted": round(float(w[on_drug.told_kidney_disease == 0].sum() / w.sum()), 3)}
    worst = pd.Series([d["drug"] for h, s in zip(hidden, shown) for a, d in zip(h["drugs"], s["drugs"])
                       if d["severity"] >= 2 and d["severity"] > a["severity"]]).value_counts()
    result["alerts_by_drug"] = worst.head(12).to_dict()
    (ROOT / "reports" / "integration_experiment.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    r = main()
    for s in r["strategies"].values():
        s.pop("curve")
    print(json.dumps(r, indent=1))
