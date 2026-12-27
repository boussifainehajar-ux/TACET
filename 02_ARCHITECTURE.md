# Technical documentation

![Architecture](architecture.svg)

## Main design decisions

| Decision | Why | Alternative rejected |
|---|---|---|
| Prolog runs as a separate process, JSON in and out | One-way dependency, works with any SWI-Prolog version, about 0.1 s per request | Python-Prolog bindings: they must match exact versions, which often breaks on Windows |
| Kleene's three truth values | Missing is not false | Closed-world assumption everywhere: would read a missing lab value as "no problem" |
| Several readings per fact | A record can contradict itself | Keep the latest value: hides the conflict |
| ML output is never sent to Prolog | A probability is not a fact | Treat risk above 50% as "low eGFR": would produce contraindications from a guess |
| Logistic regression | As good as the tree models here, and exactly explainable | Random forest, gradient boosting (both tested) |
| NumPy array for vector search | 2,080 passages: a full scan takes milliseconds | A vector database: an extra service with no benefit at this size |
| Local language model (Ollama) | Free, offline, no patient text leaves the computer | Paid cloud API |
| Plain HTML, CSS and JavaScript | No build step, so nothing extra to install | React: useful for bigger applications |
| Streamlit for the ML lab only | Ideal for exploring data, and the professor mentioned it | Streamlit for everything: too limited for the reasoning view |

## Module 1: rules (`prolog/`)

| File | Role |
|---|---|
| `kb.pl` | **What** is known: 32 drugs, class hierarchy, 45 rules, 4 reasons to keep a drug |
| `engine.pl` | **How** to reason: readings, three-valued evaluation, verdicts, questions, contradictions |
| `bridge.pl` | JSON interface for Python |
| `consult.pl` | Stand-alone terminal expert system |

Key predicates: `readings/3` (all values of a fact with their source), `eval/4` (truth of a condition with its proof), `finding/5` (rule applied to a patient), `verdict/3` and `ceiling/3` (what is certain, and the worst that is still possible), `settled/2` (they are equal), `question/5` (what to ask next).

**eGFR and creatinine clearance are different.** Labels use one or the other. eGFR (CKD-EPI 2021) needs creatinine, age and sex. Clearance (Cockcroft-Gault) also needs weight. The engine keeps them apart and rounds both to whole numbers.

**Assumptions the engine makes**, all listed on screen or here: dialysis is "no" unless stated; pregnancy is "no" for men and after 55; the prescription list is complete, except for pharmacy painkillers.

## Module 2: risk (`tacet/risk_*.py`)

- **Data.** NHANES, 24,616 adults, four survey cycles. Pregnant people and people on dialysis are excluded.
- **Target.** eGFR below 60, computed from measured creatinine.
- **Inputs.** 13 facts that need no blood test. Creatinine is **not** an input: it would leak the answer.
- **Split.** By time. Train 2013–2016, test 2017–2020 and 2021–2023.
- **Choice.** Five-fold cross-validation on training data only; simplest model within one standard error of the best.

## Module 3: library (`tacet/rag.py`)

1. **Ingest** 32 FDA labels and 16 NIDDK pages (US government sources).
2. **Chunk** by section and whole sentences, about 900 characters.
3. **Embed** with all-MiniLM-L6-v2 (ONNX), 384 numbers per passage.
4. **Search** by meaning (cosine) and by words (BM25), fused by rank. If the question names a drug, other drugs' labels are excluded.
5. **Stop** if the best similarity is below 0.45.
6. **Select** the 12 closest sentences and number them.
7. **Generate.** The model returns sentence numbers and a plain-English line. It never writes a quote.
8. **Verify.** The sentence must exist, no new number may appear, and the meaning must be close. What fails is removed and shown as removed.

*What the checker cannot catch:* a statement with the right topic and numbers but reversed meaning. That is why the quote is always shown next to it.

## API

| Method and path | Purpose |
|---|---|
| `GET /api/health` | State of the four components |
| `GET /api/kb`, `/api/cases`, `/api/reports` | Rules, demo cases, measured results |
| `POST /api/assess` | Verdicts, proofs, questions, risk |
| `POST /api/sweep` | Verdicts for many creatinine values |
| `GET /api/search`, `POST /api/answer` | Retrieval, full answer |
| `GET` and `POST /api/triage` | Board, reveal |

Interactive API documentation: `http://localhost:8000/docs`. Inputs are validated (types, ranges, allowed names), and drug names reach Prolog as data, never as code.

## Known limits

- 32 medicines, adults, American labels. Dose sizes and indications are not modelled.
- 11 of 45 rules are marked *interpreted*: the label uses words such as "advanced renal disease" and the number is ours.
- With conflicting readings, two rules can both stay open although one of them must apply. This is cautious, but less precise than possible.
- **The risk model underestimates risk for Black participants** (7.2% predicted, 11.7% observed in 2017–2020; same direction in 2021–2023). It must not decide who gets a test.
- NHANES blood pressure devices changed in 2017. Survey-design confidence intervals were not computed.
- The server has no accounts and is meant for one computer. Do not put it on the internet or enter real patients.
- One Prolog process starts per request: fine for a demo, not for many simultaneous users.

## Roadmap

1. Review of the rules by a pharmacist or nephrologist. This comes before anything else.
2. Local labels (EMA, Swissmedic or national), and French.
3. Age of the lab result, and trend over time.
4. FHIR import, so records come from a hospital format.
5. RAG questions written by other people, or FDARxBench.
6. A small user study: do people prescribe more safely with TACET?
