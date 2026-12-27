# Demonstration

## Before you start
1. Run `start.bat` and wait for the page. Click each menu once.
2. Ask one Library question, so that the language model is loaded in memory.
3. Keep `docs/screenshots/` open in case the projector or the computer fails.

## Seven-minute path

| Time | Show | Say |
|---|---|---|
| 0:00 | **Home.** Drag the slider slowly | "Her creatinine is missing. Most tools assume it is there. Watch what changes when I fill the gap." |
| 1:00 | **Consultation, Amina.** Open *metformin* | "It does not say safe. It says open, up to contraindicated, and asks for one test. Below is the proof and the label sentence." |
| 2:00 | Type creatinine **2.1** | "The question disappears, the verdict settles, and the ML model goes silent: a measurement beats a guess." |
| 2:45 | **Karim** | "The file says 88, his creatinine says 21. The system refuses to choose." |
| 3:30 | **Léa** | "150 mg/dL is impossible. It suspects µmol/L and sets the value aside." |
| 4:00 | **Triage.** Let the professor pick six people | "Real, anonymous survey participants. Can you beat the model?" |
| 5:15 | **Library.** Ask about metformin, then the snake bite | "Every claim shows its sentence. No source, no answer." |
| 6:15 | **Results** | "Our main idea lost to a simpler one. Here is the evidence." |

## Module by module, if graded separately
- **Prolog:** `swipl prolog/consult.pl`, then `demo(karim).`, `why(karim, metformin).`, `consult.`
- **ML:** `.venv\Scripts\streamlit run ml_lab.py`
- **RAG:** `.venv\Scripts\python -m tacet.rag "Is ibuprofen advised in advanced renal disease?"`

## If something fails
| Problem | Do this |
|---|---|
| The language model is slow or missing | The Library shows word-for-word quotes instead. Say that this is the designed fallback |
| The browser shows nothing | Check that the start window is open, then reload |
| Port 8000 is busy | `.venv\Scripts\python -m uvicorn tacet.api:app --port 8010` |

**Never say** that TACET is validated, that "no rule applies" means safe, or that it diagnoses kidney disease.
