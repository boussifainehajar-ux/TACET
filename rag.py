"""Module 3: retrieval-augmented answers that may only say what a source sentence supports.

ingest -> chunk -> embed -> search (vector + keyword) -> number the source sentences
-> the model picks sentences and explains them -> verify -> answer or stay silent"""
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import urllib.request
from functools import lru_cache

import numpy as np

from .risk_data import ROOT

CORPUS, INDEX, EMBEDDER = ROOT / "data" / "corpus", ROOT / "data" / "index", ROOT / "models" / "minilm"
MODEL_URL = "https://chroma-onnx-models.s3.amazonaws.com/all-MiniLM-L6-v2/onnx.tar.gz"
MODEL_SHA256 = "913d7300ceae3b2dbc2c50d1de4baacab4be7b9380491c27fab7418616a16ec3"
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
LLM = os.environ.get("TACET_LLM", "qwen2.5:3b")
MIN_SIMILARITY = 0.45  # chosen on the development half of the question set, see rag_eval.py
STOP = set("a an and are as at be by can do does for from how i if in is it my of on or should that the to was what when which who why will with you".split())


# ---------- 1. Ingest and chunk ----------
def sentences(text):
    return [s for s in re.split(r"(?<=[.;:!?])\s+(?=[A-Z0-9•(])", text) if s.strip()]


def chunk(text, size=900, overlap=1):
    """Whole sentences up to about `size` characters; the last sentence is repeated in the next chunk."""
    out, cur = [], []
    for s in sentences(text):
        for piece in (s[i:i + size] for i in range(0, len(s), size)):
            if cur and sum(map(len, cur)) + len(piece) > size:
                out.append(" ".join(cur))
                cur = cur[-overlap:] if len(cur[-1]) < size / 3 else []
            cur.append(piece)
    return out + ([" ".join(cur)] if cur else [])


def load_chunks():
    rows = []
    for f in sorted(CORPUS.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for section, text in d["sections"].items():
            for i, c in enumerate(chunk(text)):
                rows.append({"id": f"{d['id']}#{section}#{i}", "doc": d["id"], "drug": d["drug"], "title": d["title"],
                             "publisher": d["publisher"], "date": d["date"], "url": d["url"],
                             "section": section.replace("_", " ").capitalize(), "text": c})
    return rows


# ---------- 2. Embed ----------
def download_embedder():
    if (EMBEDDER / "model.onnx").exists():
        return
    raw = urllib.request.urlopen(MODEL_URL, timeout=300).read()
    if hashlib.sha256(raw).hexdigest() != MODEL_SHA256:
        raise RuntimeError("The embedding model download is corrupted. Please run setup again.")
    EMBEDDER.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for name in ("model.onnx", "tokenizer.json"):
            (EMBEDDER / name).write_bytes(tar.extractfile(f"onnx/{name}").read())


@lru_cache
def embedder():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    if not (EMBEDDER / "model.onnx").exists():
        raise RuntimeError("The embedding model is missing. Run: python -m tacet.rag download")
    tok = Tokenizer.from_file(str(EMBEDDER / "tokenizer.json"))
    tok.enable_truncation(256)
    tok.enable_padding()
    return tok, ort.InferenceSession(str(EMBEDDER / "model.onnx"), providers=["CPUExecutionProvider"])


def embed(texts, batch=32):
    tok, net = embedder()
    out = []
    for i in range(0, len(texts), batch):
        enc = tok.encode_batch(texts[i:i + batch])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        hidden = net.run(None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)})[0]
        mean = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
        out.append(mean / np.linalg.norm(mean, axis=1, keepdims=True))
    return np.concatenate(out).astype(np.float32)


def build():
    download_embedder()
    rows = load_chunks()
    INDEX.mkdir(parents=True, exist_ok=True)
    (INDEX / "chunks.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    np.save(INDEX / "vectors.npy", embed([f"{r['title']}. {r['section']}. {r['text']}" for r in rows]))
    return len(rows)


# ---------- 3. Search ----------
MIN_SUPPORT = 0.45  # similarity between a statement and its source sentence
SAME = {"renal": "kidney", "kidneys": "kidney", "hepatic": "liver"}  # labels say "renal", people say "kidney"


def words(text):
    return [SAME.get(w, w.rstrip("s")) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


@lru_cache
def index():
    rows = json.loads((INDEX / "chunks.json").read_text(encoding="utf-8"))
    vectors = np.load(INDEX / "vectors.npy")
    docs = [words(f"{r['title']} {r['section']} {r['text']}") for r in rows]
    postings, length = {}, np.array([len(d) for d in docs], float)
    for i, d in enumerate(docs):
        for w in d:
            postings.setdefault(w, {}).setdefault(i, 0)
            postings[w][i] += 1
    return rows, vectors, postings, length


def bm25(query, k1=1.5, b=0.75):
    rows, _, postings, length = index()
    s = np.zeros(len(rows))
    for w in set(words(query)):
        if w in postings:
            ids, tf = np.array(list(postings[w])), np.array(list(postings[w].values()), float)
            idf = np.log(1 + (len(rows) - len(ids) + .5) / (len(ids) + .5))
            s[ids] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length[ids] / length.mean()))
    return s


def drugs_in(text):
    names = {r["drug"] for r in index()[0] if r["drug"]}
    low = text.lower().replace("_", " ")
    return {d for d in names if d.replace("_", " ") in low}


def search(query, k=5, mode="hybrid"):
    """mode: "vector", "keyword" or "hybrid" (both rankings fused, then limited to the drugs the question names)."""
    rows, vectors, _, _ = index()
    cosine, keyword = vectors @ embed([query])[0], bm25(query)
    if mode == "vector":
        score = cosine
    elif mode == "keyword":
        score = keyword
    else:
        rank = lambda s: np.argsort(np.argsort(-s))
        score = 1 / (60 + rank(cosine)) + 1 / (60 + rank(keyword))
        named = drugs_in(query)
        if named:
            score = score * np.array([r["drug"] in named or r["drug"] is None for r in rows])
    top = np.argsort(-score, kind="stable")[:k]
    return [{**rows[i], "similarity": round(float(cosine[i]), 3)} for i in top]


# ---------- 4. Generate ----------
PROMPT = """You answer questions about medicines and kidneys from numbered source sentences.
Pick the one to three sentences that best answer the question. For each one return:
- "sentence": its number.
- "text": one short plain-English sentence that tells the reader what it says about their question. Add nothing that is not in the source sentence, and no other numbers.
- "answers_question": "yes" if the source sentence really answers what was asked, "no" if it is only on a related topic."""
# Two choices that matter for small models. Quotes are copied by the program from the sentence number,
# so they cannot be invented. And the model drafts first and judges after: asked to judge first, it gave up too often.
SCHEMA = {"type": "object", "required": ["statements"], "properties": {
    "statements": {"type": "array", "minItems": 1, "maxItems": 3, "items": {
        "type": "object", "required": ["sentence", "text", "answers_question"], "properties": {
            "sentence": {"type": "integer"}, "text": {"type": "string"}, "answers_question": {"enum": ["yes", "no"]}}}}}}


def llm_status():
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=1.5) as r:
            names = [m["name"] for m in json.load(r)["models"]]
        return LLM if LLM in names else None
    except (OSError, ValueError, KeyError):
        return None


def closest_sentences(question, passages, n):
    """The n source sentences nearest to the question, each with the passage it comes from."""
    pool = {s: p for p in reversed(passages) for s in sentences(p["text"]) if len(s.split()) > 4}
    texts = list(pool)
    sims = embed([f"{pool[s]['title']}. {s}" for s in texts]) @ embed([question])[0]
    return [(texts[i], pool[texts[i]]) for i in np.argsort(-sims)[:n]]


def generate(question, candidates):
    context = "\n".join(f"[{i}] ({p['title']}, {p['section']}) {s}" for i, (s, p) in enumerate(candidates, 1))
    body = {"model": LLM, "stream": False, "format": SCHEMA, "keep_alive": "30m",
            "options": {"temperature": 0, "seed": 0, "num_ctx": 4096, "num_predict": 300},
            "messages": [{"role": "system", "content": PROMPT},
                         {"role": "user", "content": f"Source sentences:\n{context}\n\nQuestion: {question}"}]}
    req = urllib.request.Request(f"{OLLAMA}/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.loads(json.load(r)["message"]["content"])


# ---------- 5. Verify ----------
def numbers(s):
    return set(re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3})", "", s)))


def verify(statement, candidates):
    """A statement survives only if its sentence exists, it adds no number, and it is about the same thing."""
    n, text = statement.get("sentence", 0), str(statement.get("text", "")).strip()
    if not 1 <= n <= len(candidates) or not text:
        return None, "it points to a sentence that does not exist"
    quote, passage = candidates[n - 1]
    if numbers(text) - numbers(quote):
        return None, "it contains a number that is not in its source sentence"
    a, b = embed([text, quote])
    if a @ b < MIN_SUPPORT:
        return None, "it says something different from its source sentence"
    return {"text": text, "quote": quote, "source": passage["id"]}, None


def silent(reason, passages, mode, rejected=()):
    return {"status": "silent", "reason": reason, "statements": [], "rejected": list(rejected), "passages": passages, "mode": mode}


def quotes_only(candidates, passages, mode):
    """Used without a language model: the closest source sentences, word for word."""
    return {"status": "quotes", "rejected": [], "passages": passages, "mode": mode,
            "statements": [{"text": s, "quote": s, "source": p["id"]} for s, p in candidates[:3]]}


def answer(question, k=5):
    passages, model = search(question, k), llm_status()
    mode = f"generated by {model}, every statement checked" if model else "quotes only, no language model running"
    if max(p["similarity"] for p in passages) < MIN_SIMILARITY:
        return silent("Nothing in the library is close enough to this question.", passages, mode)
    candidates = closest_sentences(question, passages, 12)
    if not model:
        return quotes_only(candidates, passages, mode)
    try:
        draft = generate(question, candidates)
    except (OSError, ValueError, KeyError):
        return quotes_only(candidates, passages, "quotes only, the language model did not answer")
    drafted = [d for d in draft.get("statements", []) if d.get("answers_question") == "yes"]
    if not drafted:
        return silent("The passages found do not answer this question.", passages, mode)
    kept, rejected = [], []
    for s in drafted:
        ok, why = verify(s, candidates)
        if ok and ok not in kept:
            kept.append(ok)
        elif why:
            rejected.append({"text": s.get("text", ""), "why": why})
    if not kept:
        return silent("An answer was drafted, but none of it could be traced to a source.", passages, mode, rejected)
    return {"status": "answered", "statements": kept, "rejected": rejected, "passages": passages, "mode": mode}


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        print(build(), "passages indexed")
    elif sys.argv[1:] == ["download"]:
        download_embedder()
        print("Embedding model ready")
    elif sys.argv[1:]:
        print(json.dumps(answer(" ".join(sys.argv[1:])), indent=1, ensure_ascii=False))
    else:
        print('Usage: python -m tacet.rag build   or   python -m tacet.rag "your question"')
