"""Download the public-domain text corpus: openFDA drug labels and NIDDK kidney pages."""
import html, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "corpus"
# our drug id -> openFDA generic_name
DRUGS = {
    "metformin": "METFORMIN HYDROCHLORIDE", "ibuprofen": "IBUPROFEN", "naproxen": "NAPROXEN",
    "meloxicam": "MELOXICAM", "celecoxib": "CELECOXIB",
    "lisinopril": "LISINOPRIL", "enalapril": "ENALAPRIL MALEATE", "losartan": "LOSARTAN POTASSIUM",
    "valsartan": "VALSARTAN", "hydrochlorothiazide": "HYDROCHLOROTHIAZIDE", "furosemide": "FUROSEMIDE",
    "chlorthalidone": "CHLORTHALIDONE", "spironolactone": "SPIRONOLACTONE",
    "potassium_chloride": "POTASSIUM CHLORIDE", "gabapentin": "GABAPENTIN", "pregabalin": "PREGABALIN",
    "rivaroxaban": "RIVAROXABAN", "apixaban": "APIXABAN",
    "allopurinol": "ALLOPURINOL", "colchicine": "COLCHICINE", "digoxin": "DIGOXIN",
    "lithium": "LITHIUM CARBONATE", "nitrofurantoin": "NITROFURANTOIN", "alendronate": "ALENDRONATE SODIUM",
    "empagliflozin": "EMPAGLIFLOZIN", "sitagliptin": "SITAGLIPTIN", "atenolol": "ATENOLOL",
    "famotidine": "FAMOTIDINE", "tramadol": "TRAMADOL HYDROCHLORIDE", "methotrexate": "METHOTREXATE",
    "trimethoprim_sulfa": "SULFAMETHOXAZOLE AND TRIMETHOPRIM", "amlodipine": "AMLODIPINE BESYLATE",
}
SECTIONS = ["boxed_warning", "indications_and_usage", "dosage_and_administration", "contraindications",
            "warnings_and_cautions", "warnings", "precautions", "drug_interactions",
            "use_in_specific_populations", "clinical_pharmacology", "overdosage"]
NIDDK = [
    "kidney-disease/kidneys-how-they-work", "kidney-disease/keeping-kidneys-safe",
    "kidney-disease/kidney-failure/what-is-kidney-failure",
    "kidney-disease/chronic-kidney-disease-ckd", "kidney-disease/chronic-kidney-disease-ckd/what-is-chronic-kidney-disease",
    "kidney-disease/chronic-kidney-disease-ckd/causes", "kidney-disease/chronic-kidney-disease-ckd/tests-diagnosis",
    "kidney-disease/chronic-kidney-disease-ckd/managing", "kidney-disease/chronic-kidney-disease-ckd/prevention",
    "kidney-disease/chronic-kidney-disease-ckd/eating-nutrition",
    "kidney-disease/high-blood-pressure", "kidney-disease/anemia",
]
PRO = [
    "research-funding/research-programs/kidney-clinical-research-epidemiology/laboratory/glomerular-filtration-rate-equations/adults",
    "health-information/professionals/advanced-search/explain-kidney-test-results",
    "health-information/professionals/clinical-tools-patient-management/kidney-disease/identify-manage-patients/evaluate-ckd/assess-urine-albumin",
    "health-information/professionals/clinical-tools-patient-management/kidney-disease/identify-manage-patients/evaluate-ckd",
]


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001 - retried, then reported
            err = e
            time.sleep(2 ** attempt)
    print("FAILED", url, err, file=sys.stderr)
    return None


def squash(s):
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def fetch_label(drug, generic):
    q = urllib.parse.quote(f'openfda.generic_name.exact:"{generic}" AND openfda.product_type:"HUMAN PRESCRIPTION DRUG"')
    raw = get(f"https://api.fda.gov/drug/label.json?search={q}&limit=25")
    if not raw:
        return None
    # The most complete label wins; ties go to the most recent.
    best = max(json.loads(raw)["results"],
               key=lambda r: (sum(k in r for k in SECTIONS), r.get("effective_time", "")))
    return {
        "id": f"fda-{drug}", "drug": drug, "title": f"{drug.replace('_', ' ').title()} label",
        "publisher": "FDA (openFDA)", "date": best.get("effective_time", ""),
        "url": f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={best['set_id']}",
        "manufacturer": (best.get("openfda", {}).get("manufacturer_name") or [""])[0],
        "sections": {k: squash(" ".join(best[k])) for k in SECTIONS if k in best},
    }


def fetch_page(path):
    raw = get("https://www.niddk.nih.gov/" + path)
    if not raw:
        return None
    title = squash(re.search(r"<title>(.*?)</title>", raw, re.S)[1]).split(" - NIDDK")[0].split(" | ")[0]
    body = re.search(r"<main.*?</main>", raw, re.S)
    body = re.sub(r"<(script|style|nav|svg|form|button)\b.*?</\1>", " ", body[0] if body else raw, flags=re.S)
    parts = re.split(r"<h[23][^>]*>(.*?)</h[23]>", body, flags=re.S)
    text = lambda s: squash(re.sub(r"<[^>]+>", " ", s))
    sections = {}
    for head, content in zip(["Overview"] + parts[1::2], parts[0::2]):
        if len(text(content)) > 120:
            sections[text(head)] = text(content)
    return {"id": "niddk-" + "-".join(path.split("/")[-2:]).lower(), "drug": None,
            "title": title, "publisher": "NIDDK (NIH)", "date": "", "url": "https://www.niddk.nih.gov/" + path,
            "sections": sections}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    docs = [fetch_label(d, g) for d, g in DRUGS.items()]
    docs += [fetch_page("health-information/" + p) for p in NIDDK] + [fetch_page(p) for p in PRO]
    for d in filter(None, docs):
        (OUT / f"{d['id']}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        print(d["id"], d["date"], len(d["sections"]), sum(map(len, d["sections"].values())))
