"""The web application: one FastAPI process serving the three modules and the interface."""
import json
from functools import lru_cache
from typing import Annotated, Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from . import rag, risk, symbolic
from .experiment import patient
from .risk_data import ROOT, load

app = FastAPI(title="TACET", description="Kidney-safe prescribing when the lab value is missing. Educational prototype.")

Number = Annotated[float, Field(ge=0, le=5000, allow_inf_nan=False)]
YesNo = Literal["yes", "no"]
# A list means "the record contains several values": the engine then reports the conflict.
Reading = Number | Annotated[list[Number], Field(min_length=1, max_length=4)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Facts(Strict):
    age: Annotated[float, Field(ge=0, le=120)] | None = None
    sex: Literal["female", "male"] | None = None
    weight: Number | None = None
    creatinine: Reading | None = None
    egfr: Reading | None = None
    crcl: Reading | None = None
    potassium: Reading | None = None
    pregnant: YesNo | None = None
    dialysis: YesNo | None = None
    diabetes: YesNo | None = None
    heart_failure: YesNo | None = None
    otc_nsaid: YesNo | None = None


class RiskInputs(Strict):
    """Extra inputs used only by the statistical model."""
    bmi: Annotated[float, Field(ge=10, le=90)] | None = None
    waist: Annotated[float, Field(ge=40, le=200)] | None = None
    sbp: Annotated[float, Field(ge=60, le=260)] | None = None
    dbp: Annotated[float, Field(ge=30, le=160)] | None = None
    hypertension: YesNo | None = None
    cholesterol: YesNo | None = None
    heart_disease: YesNo | None = None
    stroke: YesNo | None = None
    smoker: YesNo | None = None


Drug = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_ -]{1,40}$")]


class Record(Strict):
    facts: Facts = Facts()
    risk: RiskInputs = RiskInputs()
    drugs: Annotated[list[Drug], Field(max_length=25)] = []

    def for_prolog(self):
        whole = lambda v: [whole(x) for x in v] if isinstance(v, list) else int(v) if isinstance(v, float) and v.is_integer() else v
        return {"id": "record", "facts": {k: whole(v) for k, v in self.facts.model_dump(exclude_none=True).items()}, "drugs": self.drugs}

    def for_model(self):
        f, extra = self.facts, self.risk.model_dump()
        both = extra | {"age": f.age, "female": None if f.sex is None else float(f.sex == "female"),
                        "diabetes": f.diabetes, "heart_failure": f.heart_failure}
        return {k: {"yes": 1.0, "no": 0.0}.get(v, v) for k, v in both.items()}


class Sweep(Record):
    creatinine: Annotated[list[Annotated[float, Field(ge=0.1, le=20)]], Field(min_length=1, max_length=80)]


class Question(Strict):
    question: Annotated[str, StringConstraints(min_length=3, max_length=400, strip_whitespace=True)]


class Picks(Strict):
    picks: Annotated[list[int], Field(max_length=24)]


@app.exception_handler(symbolic.PrologError)
def prolog_down(_: Request, e: symbolic.PrologError):
    return JSONResponse({"detail": f"The rule engine is not available. {e}"}, status_code=503)


@app.get("/api/health")
def health():
    checks = {}
    for name, probe in {"rules": lambda: len(symbolic.knowledge_base()["rules"]), "risk_model": lambda: risk.bundle()["name"],
                        "library": lambda: len(rag.index()[0]), "language_model": rag.llm_status}.items():
        try:
            checks[name] = probe()
        except Exception as e:  # noqa: BLE001 - the point of this endpoint is to report any failure
            checks[name] = f"error: {e}"
    return checks


@app.get("/api/kb")
def kb():
    return symbolic.knowledge_base()


@app.get("/api/cases")
def cases():
    return json.loads((ROOT / "data" / "cases.json").read_text(encoding="utf-8"))


@app.post("/api/assess")
def assess(record: Record):
    result = symbolic.assess(record.for_prolog())
    known = {f["fact"]: f for f in result["facts"]}["egfr"]
    if result["scope"] != "ok":
        result["risk"] = {"available": False, "reason": "The model was trained on adults only."}
    elif known["status"] == "known":
        result["risk"] = {"available": False, "reason": "A kidney value is on record. An estimate would add nothing, so the model stays silent."}
    else:
        result["risk"] = risk.risk(record.for_model())
    return result


@app.post("/api/sweep")
def sweep(request: Sweep):
    return symbolic.sweep(request.for_prolog(), request.creatinine)


@app.get("/api/search")
def search(q: Annotated[str, Query(min_length=3, max_length=400)]):
    return rag.search(q)


@app.post("/api/answer")
def answer(q: Question):
    return rag.answer(q.question)


# ---------- Triage: real NHANES participants with their creatinine hidden ----------
@lru_cache
def ward(size=24, alerts=6, seed=7):
    """24 real people whose verdicts wait for a creatinine. Alerts are over-represented (6 of 24) so a demo has something to find."""
    df = load()
    df = df[(df.cycle == "2017-2020") & df.drugs.notna()].sample(900, random_state=seed)
    known = {d["drug"] for d in symbolic.knowledge_base()["drugs"]}
    rows = [r for r in df.itertuples() if patient(r, known, True)["drugs"]]
    hidden, shown = (symbolic.assess_many([patient(r, known, h) for r in rows]) for h in (True, False))
    pool = {True: [], False: []}
    for row, h, s in zip(rows, hidden, shown):
        if any(q["fact"] == "creatinine" for q in h["questions"]):
            new = [d for a, d in zip(h["drugs"], s["drugs"]) if d["severity"] >= 2 and d["severity"] > a["severity"]]
            clearance = next(f["readings"] for f in s["facts"] if f["fact"] == "crcl")
            pool[bool(new)].append((row, new, clearance[0]["value"] if clearance else None))
    chosen = pool[True][:alerts] + pool[False][:size - alerts]
    chosen = [chosen[i] for i in np.random.default_rng(seed).permutation(len(chosen))]
    values = pd.DataFrame([r._asdict() for r, *_ in chosen])
    return chosen, risk.risk_many(values.astype(object).where(values.notna(), None).to_dict("records"))


@app.get("/api/triage")
def triage():
    chosen, _ = ward()
    known = {d["drug"] for d in symbolic.knowledge_base()["drugs"]}
    yes = lambda v: None if pd.isna(v) else bool(v)
    return [{"id": i, "age": int(r.age), "sex": "female" if r.female else "male", "drugs": patient(r, known, True)["drugs"],
             "hypertension": yes(r.hypertension), "diabetes": yes(r.diabetes), "heart_failure": yes(r.heart_failure)}
            for i, (r, *_) in enumerate(chosen)]


@app.post("/api/triage")
def reveal(request: Picks):
    chosen, scores = ward()
    picks = {p for p in request.picks if 0 <= p < len(chosen)}
    if not picks:
        raise HTTPException(422, "Choose at least one person to test.")
    model = set(np.argsort(-scores)[:len(picks)].tolist())
    hits = {i for i, (_, new, _) in enumerate(chosen) if new}
    return {"tests": len(picks), "alerts": len(hits), "you": len(picks & hits), "model": len(model & hits),
            "chance": round(len(picks) * len(hits) / len(chosen), 1),
            "people": [{"id": i, "egfr": round(r.egfr), "creatinine": r.creatinine, "clearance": clearance, "risk": round(float(scores[i]), 3), "picked": i in picks,
                        "model_pick": i in model, "alerts": [{"drug": d["drug"], "verdict": d["verdict"]} for d in new]}
                       for i, (r, new, clearance) in enumerate(chosen)]}


@app.get("/api/reports")
def reports():
    names = ["ml_metrics", "integration_experiment", "rag_retrieval", "rag_answers"]
    files = {n: ROOT / "reports" / f"{n}.json" for n in names}
    return {n: json.loads(f.read_text(encoding="utf-8")) if f.exists() else None for n, f in files.items()}


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
