# Research, comparison and decision

## 1. What the professor asked, and what is unclear

| Subject | Requirement on the board | Where TACET answers it |
|---|---|---|
| 1. Symbolic AI | Healthcare case, formal logic, facts and rules, SWI-Prolog, working expert system | `prolog/` |
| 2. ML / data mining | Application domain, Python, relevant techniques, visualisation, Streamlit and Joblib | `tacet/risk_*.py`, `ml_lab.py` |
| 3. Generative AI | RAG, scientific assistant, retrieval, grounded answers | `tacet/rag.py` |

**To confirm with your professor.** The board does not say:
1. whether you must do one subject or all three;
2. whether one project may cover several subjects;
3. whether work is individual or in a group, and which format is handed in (report, code, defence).

**Decision: option C.** Three modules that each run, are tested and can be graded alone, sharing one healthcare question and an optional common interface. If the professor wants one subject, hand in one module. If three separate projects are required, hand in three folders. If integration is allowed, show the platform. No answer to the questions above makes the work unusable.

| Hand in only | Files | Run with |
|---|---|---|
| Subject 1 | `prolog/`, `tests/test_kb.py`, `tests/test_engine.py` | `swipl prolog/consult.pl` |
| Subject 2 | `tacet/risk_data.py`, `risk_train.py`, `risk.py`, `ml_lab.py`, `data/nhanes_adults.csv.gz` | `streamlit run ml_lab.py` |
| Subject 3 | `tacet/rag.py`, `rag_eval.py`, `data/corpus`, `data/index` | `python -m tacet.rag "question"` |

## 2. Sixteen ideas compared

Scores from 1 to 5 are **our judgement**, informed by the searches below, not measurements. O originality, T technical depth, H healthcare relevance, A academic fit, F feasibility, D demo, P portfolio, N next steps.

| # | Idea | O | T | H | A | F | D | P | N | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Kidney-safe prescribing when the lab value is missing** (all subjects) | 4 | 5 | 5 | 5 | 4 | 5 | 5 | 5 | **38** |
| 2 | Clinical guideline conflicts in patients with several diseases (S1) | 4 | 5 | 5 | 5 | 2 | 4 | 5 | 5 | 35 |
| 3 | Potentially inappropriate medicines in older adults, STOPP/START (S1) | 3 | 4 | 5 | 5 | 3 | 4 | 4 | 4 | 32 |
| 4 | Explainable matching of patients to clinical trials (S1, S3) | 3 | 5 | 4 | 4 | 3 | 4 | 4 | 5 | 32 |
| 5 | Antibiotic choice assistant with resistance prediction (S1, S2) | 3 | 4 | 5 | 5 | 2 | 4 | 4 | 5 | 32 |
| 6 | Grounded assistant over drug labels (S3) | 2 | 4 | 4 | 5 | 5 | 4 | 4 | 4 | 32 |
| 7 | Rare disease suggestions from phenotype terms (S1, S3) | 3 | 5 | 5 | 4 | 2 | 4 | 4 | 4 | 31 |
| 8 | Side-effect signal detection in FDA reports (S2) | 3 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 31 |
| 9 | Vaccination catch-up scheduler (S1) | 2 | 4 | 5 | 5 | 4 | 4 | 3 | 3 | 30 |
| 10 | Early sepsis warning (S2) | 1 | 5 | 5 | 4 | 3 | 4 | 3 | 4 | 29 |
| 11 | Maternal risk triage (S1, S2) | 2 | 3 | 5 | 4 | 4 | 3 | 3 | 4 | 28 |
| 12 | Kidney-friendly meal planner (S1) | 3 | 3 | 4 | 4 | 4 | 4 | 3 | 3 | 28 |
| 13 | Drug interaction checker alone (S1) | 1 | 3 | 5 | 5 | 5 | 3 | 2 | 3 | 27 |
| 14 | Hospital readmission prediction (S2) | 1 | 3 | 4 | 4 | 4 | 3 | 2 | 3 | 24 |
| 15 | Symptom checker in Prolog (S1) | 1 | 2 | 4 | 5 | 5 | 3 | 1 | 2 | 23 |
| 16 | Diabetes or heart disease predictor (S2) | 1 | 2 | 4 | 4 | 5 | 2 | 1 | 2 | 21 |

Ideas 15 and 16 are what most student repositories contain. Idea 2 scored well but needs guideline texts we may not redistribute, and expert validation we do not have.

## 3. What already exists

We read search results and abstracts, not every full paper.

| Work | What it does | What it means for us |
|---|---|---|
| [Chen et al., 2017](https://arxiv.org/pdf/1707.04957) | Heart-failure guideline in logic programming; abduction finds missing conditions | Asking for missing facts with logic is **not new**. We apply it to kidneys and prescribing |
| [Swiss "triple whammy" alert, 2024](https://link.springer.com/article/10.1007/s40801-023-00405-y) | Hospital alert that also considers a missing creatinine | Confirms the problem is real |
| [Alerts with missing creatinine](https://pmc.ncbi.nlm.nih.gov/articles/PMC5052546) and related studies | Many renal alerts are overridden; some only say the value is missing | Motivates asking only when the answer matters |
| [MERWACS, 2026](https://ideas.repec.org/a/plo/pdig00/0001486.html) | Lab-free kidney disease screening on NHANES, AUC about 0.68 to 0.73 | Same data source. **Their target and predictors differ, so AUCs must not be compared directly** |
| [PharmGraph-Auditor, 2026 preprint](https://arxiv.org/abs/2603.10891) | Prescription checks that flag information gaps | Closest recent relative, built on a knowledge graph and language models |
| [Retrieval over KDIGO guidelines](https://pmc.ncbi.nlm.nih.gov/articles/PMC10972059) | Kidney chatbots | RAG in nephrology is **not new** |
| [EHRLICH](https://github.com/memgonzales/medical-expert-ehrlich) | Prolog diagnosis with certainty factors | A good student-scale Prolog system |
| [FDARxBench, 2026 preprint](https://arxiv.org/html/2603.19539v1) | Question benchmark over FDA labels | A candidate for a stronger future evaluation |

**What we can honestly claim as our combination.** We did not find a project that joins these four things: three-valued rules with every rule tied to a word-for-word label quote; a risk model that is used only while the fact is missing and never becomes a fact; an assistant that may only quote; and a test of the whole on real survey participants. We cannot claim that none exists.

## 4. Why this idea won

- Each module has a **job the others cannot do**. Rules cannot say how likely a missing value is. A probability cannot prove a contraindication. Neither can show the source text.
- One principle joins them: **stay silent rather than guess**.
- The data is real, public and free, so the results can be checked.
- It gives a live demo in under a minute: drag a slider, see the verdicts change.

*The name was not checked for trademarks.*
