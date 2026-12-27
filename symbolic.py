"""Module 1 bridge: send JSON to SWI-Prolog, get JSON back."""
import json
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

BRIDGE = Path(__file__).resolve().parents[1] / "prolog" / "bridge.pl"


class PrologError(RuntimeError):
    pass


def swipl_path():
    """SWIPL variable, then PATH, then the default Windows install folder."""
    for p in (os.environ.get("SWIPL"), shutil.which("swipl"), r"C:\Program Files\swipl\bin\swipl.exe"):
        if p and Path(p).exists():
            return p
    raise PrologError("SWI-Prolog was not found. Install it from swi-prolog.org or set the SWIPL variable.")


def ask(request, timeout=20):
    try:
        run = subprocess.run([swipl_path(), str(BRIDGE)], input=json.dumps(request), capture_output=True,
                             text=True, encoding="utf-8", timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise PrologError("The Prolog engine took too long to answer.") from e
    if run.returncode != 0:
        raise PrologError(run.stderr.strip()[-500:] or "The Prolog engine failed.")
    return json.loads(run.stdout)


def assess_many(patients, timeout=600):
    return ask({"mode": "assess", "patients": patients}, timeout)["results"]


def assess(patient):
    return assess_many([patient], 20)[0]


def sweep(patient, creatinine):
    return ask({"mode": "sweep", "patient": patient, "creatinine": creatinine})["points"]


@lru_cache
def knowledge_base():
    return ask({"mode": "kb"})
