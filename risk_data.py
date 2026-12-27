"""Module 2, step 1: turn raw NHANES files into one table of adults."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "nhanes"
TABLE = ROOT / "data" / "nhanes_adults.csv.gz"
CYCLES = {"2013-2014": "{}_H", "2015-2016": "{}_I", "2017-2020": "P_{}", "2021-2023": "{}_L"}
FEATURES = ["age", "female", "bmi", "waist", "sbp", "dbp", "hypertension", "diabetes",
            "cholesterol", "heart_failure", "heart_disease", "stroke", "smoker"]


def ckd_epi_2021(creatinine, age, female):
    """eGFR in mL/min/1.73 m2 (race-free 2021 creatinine equation). Same formula as engine.pl."""
    k = np.where(female, 0.7, 0.9)
    a = np.where(female, -0.241, -0.302)
    r = creatinine / k
    return 142 * np.minimum(r, 1) ** a * np.maximum(r, 1) ** -1.2 * 0.9938 ** age * np.where(female, 1.012, 1.0)


def yes_no(s):
    return s.map({1.0: 1.0, 2.0: 0.0})  # refused / don't know become missing


def load_cycle(cycle, pattern):
    read = lambda t: pd.read_sas(RAW / f"{pattern.format(t)}.XPT", encoding="latin1").set_index("SEQN")
    old_bp = cycle < "2017"
    demo, bio, bmx, diq, bpq, mcq, kiq, smq, bp = (
        read(t) for t in ["DEMO", "BIOPRO", "BMX", "DIQ", "BPQ", "MCQ", "KIQ_U", "SMQ", "BPX" if old_bp else "BPXO"])
    df = pd.DataFrame({
        "cycle": cycle, "age": demo.RIDAGEYR, "female": (demo.RIAGENDR == 2).astype(float),
        "ethnicity": demo.RIDRETH3.map({1: "Mexican American", 2: "Other Hispanic", 3: "White", 4: "Black", 6: "Asian", 7: "Other"}),
        "pregnant": (demo.RIDEXPRG == 1).astype(float),
        "survey_weight": demo["WTMECPRP" if cycle == "2017-2020" else "WTMEC2YR"],
    })
    prefix = "BPX" if old_bp else "BPXO"
    # Diastolic zeros are artefacts of the older cuff method, not pressures.
    readings = lambda kind: bp[[f"{prefix}{kind}{i}" for i in (1, 2, 3)]].where(lambda x: x > 1).mean(axis=1)
    columns = {
        "creatinine": bio.LBXSCR, "weight": bmx.BMXWT, "bmi": bmx.BMXBMI, "waist": bmx.BMXWAIST,
        "sbp": readings("SY"), "dbp": readings("DI"),
        "hypertension": yes_no(bpq.BPQ020), "cholesterol": yes_no(bpq.BPQ080),
        "diabetes": diq.DIQ010.map({1.0: 1.0, 2.0: 0.0, 3.0: 0.0}),
        "heart_failure": yes_no(mcq.MCQ160B), "stroke": yes_no(mcq.MCQ160F),
        "heart_disease": pd.concat([yes_no(mcq.MCQ160C), yes_no(mcq.MCQ160E)], axis=1).max(axis=1),
        "smoker": yes_no(smq.SMQ020), "told_kidney_disease": yes_no(kiq.KIQ022), "dialysis": yes_no(kiq.KIQ025),
    }
    df = df.join(pd.DataFrame(columns))
    if cycle != "2021-2023":  # drug names were not released for the latest cycle
        rx = read("RXQ_RX").RXDDRUG.replace("", np.nan).dropna()
        df["drugs"] = rx.groupby(level=0).agg(lambda s: "|".join(sorted(set("; ".join(s).lower().split("; ")))))
    return df


def build():
    df = pd.concat(load_cycle(c, p) for c, p in CYCLES.items())
    adults = df[(df.age >= 18) & (df.pregnant == 0) & (df.dialysis != 1) & df.creatinine.notna()].copy()
    adults["egfr"] = ckd_epi_2021(adults.creatinine, adults.age, adults.female == 1).round(1)
    adults["low_egfr"] = (adults.egfr < 60).astype(int)
    adults = adults.drop(columns=["pregnant", "dialysis"])
    adults.to_csv(TABLE, float_format="%.6g")
    return adults


def load():
    return pd.read_csv(TABLE, index_col="SEQN", compression="gzip")


if __name__ == "__main__":
    d = build()
    print(d.groupby("cycle").agg(n=("age", "size"), low_egfr=("low_egfr", "sum"), share=("low_egfr", "mean")).round(3))
    print(d[FEATURES].isna().mean().round(3).to_string())
