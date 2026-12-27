"""Measure module 3.  python -m tacet.rag_eval retrieval   (seconds)
                      python -m tacet.rag_eval answers     (minutes, needs the language model)"""
import json
import re
import sys
import time

from . import rag
from .risk_data import ROOT

QUESTIONS = json.loads((ROOT / "data" / "rag_questions.json").read_text(encoding="utf-8"))
ANSWERABLE, UNANSWERABLE = [q for q in QUESTIONS if q["doc"]], [q for q in QUESTIONS if not q["doc"]]


def relevant(p, q):
    return p["doc"].startswith(q["doc"]) and re.search(q["gold"], p["text"]) is not None


def retrieval():
    out = {"questions": len(ANSWERABLE), "modes": {}}
    for mode in ["keyword", "vector", "hybrid"]:
        ranks = [next((i for i, p in enumerate(rag.search(q["q"], 10, mode), 1) if relevant(p, q)), None) for q in ANSWERABLE]
        out["modes"][mode] = {"hit@1": sum(r == 1 for r in ranks), "hit@5": sum(bool(r and r <= 5) for r in ranks),
                              "mrr@10": round(sum(1 / r for r in ranks if r) / len(ranks), 3),
                              "missed_at_5": [q["q"] for q, r in zip(ANSWERABLE, ranks) if not r or r > 5]}
    # The similarity cut-off is picked on even-numbered questions and reported on odd-numbered ones.
    best = lambda q: max(p["similarity"] for p in rag.search(q["q"]))
    pos, neg = [best(q) for q in ANSWERABLE], [best(q) for q in UNANSWERABLE]
    out["similarity"] = {"cutoff": rag.MIN_SIMILARITY, "lowest_answerable_dev": min(pos[::2]),
                         "held_out": {"answerable_kept": sum(s >= rag.MIN_SIMILARITY for s in pos[1::2]), "answerable": len(pos[1::2]),
                                      "unanswerable_stopped": sum(s < rag.MIN_SIMILARITY for s in neg[1::2]), "unanswerable": len(neg[1::2])},
                         "answerable": sorted(pos), "unanswerable": sorted(neg)}
    return out


def answers():
    rows = []
    for q in QUESTIONS:
        t = time.time()
        a = rag.answer(q["q"])
        docs = {p["id"]: p for p in a["passages"]}
        on_target = bool(q["doc"]) and any(relevant(docs[s["source"]], q) for s in a["statements"])
        rows.append({"q": q["q"], "should_answer": bool(q["doc"]), "status": a["status"], "cites_relevant_passage": on_target,
                     "statements": a["statements"], "rejected": a["rejected"], "seconds": round(time.time() - t, 1)})
        print(rows[-1]["status"], on_target, rows[-1]["seconds"], q["q"], flush=True)
    yes, no = [r for r in rows if r["should_answer"]], [r for r in rows if not r["should_answer"]]
    return {"model": rag.llm_status(), "answerable": len(yes), "answered": sum(r["status"] == "answered" for r in yes),
            "answered_citing_a_relevant_passage": sum(r["cites_relevant_passage"] for r in yes),
            "unanswerable": len(no), "stayed_silent": sum(r["status"] == "silent" for r in no),
            "statements_shown": sum(len(r["statements"]) for r in rows), "statements_rejected_by_the_checker": sum(len(r["rejected"]) for r in rows),
            "median_seconds": sorted(r["seconds"] for r in rows)[len(rows) // 2], "rows": rows}


if __name__ == "__main__":
    kind = sys.argv[1]
    result = {"retrieval": retrieval, "answers": answers}[kind]()
    (ROOT / "reports" / f"rag_{kind}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=1))
