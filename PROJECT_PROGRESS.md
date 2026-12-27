# Project progress

| Stage | State | Result |
|---|---|---|
| 1. Understand the three subjects | Done | Open questions for the professor listed in `docs/01` |
| 2. Research | Done | Search results and abstracts read, not every full paper |
| 3. Compare ideas | Done | 16 ideas scored; the scores are our judgement |
| 4. Select | Done | Kidney-safe prescribing with missing lab values |
| 5. Architecture | Done | Three independent modules, one optional interface |
| 6. Rules | Done | 32 medicines, 45 rules, each tied to a label quote |
| 7. Risk model | Done | Tested on people surveyed in later years |
| 8. Library | Done | Hybrid search, local language model, answer checker |
| 9. Interface | Done | Five pages, checked at 1360 and 390 pixels wide |
| 10. Tests and evaluation | Done | `reports/` |
| 11. Documentation and slides | Done | `docs/` |
| 12. Demo preparation | Done | `docs/05_DEMO.md` |

## Problems met and what we did

| Problem | Decision |
|---|---|
| The model reworded "exact" quotes | It now returns a sentence number and the program copies the quote |
| The model refused almost every question | It drafts first and judges afterwards |
| A smaller model answered about the wrong medicine | Changed to `qwen2.5:3b` |
| Shorter passages (700 characters) were found less often | Returned to 900 |
| Spironolactone looked safer as kidneys got worse | New rule, and a test over every medicine |
| Two label files described another form of the medicine | Dabigatran and diclofenac removed |
| Risk × possible change did worse than risk alone | Reported, and not used in the application |
| The model underestimates risk for Black participants | Shown on the Results page and in the limits. Not corrected |

## Not verified

- `setup.bat` and `start.bat` have not been run on a Windows computer. We only checked that every Python package has a Windows version for Python 3.12.
- No pharmacist, doctor or professor has reviewed the rules.
- No user study, no test with a screen reader, no load test.
- Independent questions for the library: the 40 questions are our own.

## To confirm with the professor

One subject or all three? May one project cover several? Individual or group? Which format is handed in? Is a declaration of AI use needed?
