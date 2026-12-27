# TACET

**Kidney-safe prescribing when the lab value is missing.** Three kinds of AI that stay silent rather than guess.

> Educational prototype. Not a medical device, not clinically validated. Do not use it for real patients.

Many medicines depend on how well the kidneys work, but the blood result is sometimes missing or contradictory. TACET answers three separate questions:

| Module | Question | Technology |
|---|---|---|
| 1. Rules | What is certain, what is still open, and which fact would settle it? | SWI-Prolog, three-valued logic |
| 2. Risk | While the result is missing, how likely is weak kidney function? | scikit-learn, Joblib, Streamlit |
| 3. Library | What does the official label say, word for word? | RAG: embeddings, BM25, local language model |

The probability from module 2 **never** becomes a fact for module 1. *Tacet* is the word in a musical score that tells a player to stay silent.

![Consultation](docs/screenshots/d-amina.png)

## Install on Windows

1. Install [Python 3.12](https://www.python.org/downloads/) and keep the "py launcher" option ticked.
2. Install [SWI-Prolog](https://www.swi-prolog.org/download/stable) (64-bit).
3. Optional, for written answers in the Library: install [Ollama](https://ollama.com/download). Without it, the Library shows the matching label quotes.
4. Double-click `setup.bat`. It needs the internet once: about 90 MB for the search model, plus the Python packages, plus about 2 GB if Ollama is installed.
5. Double-click `start.bat`. TACET opens at <http://localhost:8000>.

If SWI-Prolog is in an unusual folder, set the environment variable `SWIPL` to the full path of `swipl.exe`.

## Install on Linux or macOS

Install Python 3.12+ and SWI-Prolog, then:

```bash
python3 -m venv .venv
```
```bash
.venv/bin/pip install -r requirements.txt
```
```bash
.venv/bin/python -m tacet.rag download
```
```bash
.venv/bin/python -m uvicorn tacet.api:app --port 8000
```

## Run one module alone

On Windows, replace `.venv/bin/` with `.venv\Scripts\`.

```bash
swipl prolog/consult.pl
```
```bash
.venv/bin/streamlit run ml_lab.py
```
```bash
.venv/bin/python -m tacet.rag "Is ibuprofen advised in advanced renal disease?"
```

## Tests

```bash
.venv/bin/python -m pytest
```

The interface has its own click test: `node tests/ui_check.js` (needs Node and Playwright, with TACET running). The last run of both is saved in [`reports/test_results.txt`](reports/test_results.txt).

## Measured results

| What | Result |
|---|---|
| Risk model, people surveyed later | AUC 0.888 (2017–2020) and 0.866 (2021–2023) |
| Age alone, for comparison | AUC 0.867 and 0.845 |
| People whose verdicts need no kidney test | 735 of 3,049 (24%) |
| Tests to find 80% of hidden problems | model 950, oldest first 988, **our combined idea 1,169**, random 1,855 |
| Correct passage in the first five | 28 of 30 questions |
| Answers citing a correct passage | 26 of 30 questions (29 answered at all) |
| Stayed silent when the library has no answer | 10 of 10 questions |

Our main idea, multiplying risk by the size of the possible change, lost to risk alone. The model is not proven better than "oldest first": the intervals overlap. The 40 library questions were written by us and used during tuning, so those scores are optimistic.

## Limits

- 32 medicines, adults, American labels. No pharmacist has reviewed the 45 rules. 11 use a threshold that is our reading of vague label wording.
- **The risk model underestimates risk for Black participants** (7.2% predicted, 11.7% observed).
- One blood sample shows a low eGFR, not chronic kidney disease.
- The answer checker catches wrong numbers and off-topic claims, not a reversed meaning. Always read the quote.
- No accounts and no encryption: run it on your own computer only.

## Documentation

| File | Content |
|---|---|
| [01 Research and decision](docs/01_RESEARCH_AND_DECISION.md) | 16 ideas compared, prior work, why this one |
| [02 Architecture](docs/02_ARCHITECTURE.md) | Design decisions, modules, API, limits, roadmap |
| [03 Learning guide](docs/03_LEARNING_GUIDE.md) | Every component explained from zero, with exercises |
| [04 Professor questions](docs/04_PROFESSOR_QUESTIONS.md) | Likely questions with honest answers |
| [05 Demo](docs/05_DEMO.md) | Seven-minute script and backup plan |
| [Presentation](docs/TACET_presentation.pptx) | Slides with speaker notes |
| [Progress](PROJECT_PROGRESS.md) | What was done, problems, what is untested |

## Folders

`prolog/` rules and engine · `tacet/` Python modules and server · `web/` interface · `ml_lab.py` Streamlit · `data/` corpus, survey data, demo cases, `sample_patients.csv` to try in Streamlit · `models/` trained model · `reports/` measured results · `scripts/` data download and slides · `tests/`

To rebuild from the original sources: `scripts/fetch_corpus.py`, `python -m tacet.rag build`, `scripts/fetch_nhanes.py`, `python -m tacet.risk_train`, `python -m tacet.experiment`.

## Sources and licences

- Drug labels: [openFDA](https://open.fda.gov/). Kidney information: [NIDDK](https://www.niddk.nih.gov/). Survey data: [CDC NHANES](https://wwwn.cdc.gov/nchs/nhanes/). None of them endorses this project.
- Fonts: Schibsted Grotesk and Newsreader, SIL Open Font License (`web/fonts/LICENSE.txt`).
- Embeddings: all-MiniLM-L6-v2, Apache 2.0. The language model is downloaded by you through Ollama: check its licence before any commercial use.
- The demo patients are invented. Triage uses anonymous public survey records.
