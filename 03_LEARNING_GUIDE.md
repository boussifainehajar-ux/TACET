# Learning guide

Written for you, from zero. Plan about two weeks at an hour a day. Do the exercises: they are what makes you able to defend the project.

## The idea in one minute
Many medicines depend on how well the kidneys work. That is measured with a blood test, **creatinine**. Sometimes the result is missing. TACET then does three separate things:
- **Rules (Prolog):** "Metformin is contraindicated *if* eGFR is below 30. I do not know eGFR, so this is open. Please measure creatinine."
- **Risk (ML):** "For someone like her, the chance of eGFR below 60 is about 25%."
- **Sources (RAG):** "Here is the sentence in the official label."

## Medical words you need

| Word | Meaning |
|---|---|
| Creatinine | Waste from muscles. Weak kidneys leave more of it in the blood |
| eGFR | Estimated filtering speed, from creatinine, age and sex. About 90 or more is usual, below 60 is reduced |
| Creatinine clearance | An older estimate that also uses weight. Some drug labels use it |
| Contraindicated | Must not be used |
| Triple whammy | A painkiller like ibuprofen, plus a blood-pressure blocker like lisinopril, plus a diuretic: together they can injure the kidneys |

---
## Days 1 to 5: Prolog

**Facts** state what is true. **Rules** say what follows.
```prolog
drug_class(ibuprofen, nsaid).          % ibuprofen is an NSAID
isa(D, C) :- drug_class(D, C0), up(C0, C).   % D is a C if its class leads up to C
```
Capital letters are variables. `:-` reads "if", and a comma reads "and". You ask questions, and Prolog searches for values that make them true.

**Try it.** Run `swipl prolog/consult.pl`, then:
```prolog
?- kb:isa(lisinopril, X).        % press ; to see every answer
?- demo(amina).
?- why(amina, metformin).
```

**One rule, piece by piece** (`prolog/kb.pl`)
```prolog
rule(metformin_severe,        % name
     [metformin],             % trigger: which medicines
     renal(egfr, 30),         % condition: eGFR below 30, or on dialysis
     contraindicated,         % verdict
     'Metformin is ...',      % message
     explicit,                % the label states this number
     source('fda-metformin', 'are contraindicated in ...')).   % proof of origin
```
In formal logic: ∀p ( takes(p, metformin) ∧ (eGFR(p) < 30 ∨ dialysis(p)) → contraindicated(p, metformin) )

**Three truth values** (`eval/4`, `all_of`, `any_of` in `engine.pl`)

| A | B | A and B | A or B |
|---|---|---|---|
| true | unknown | unknown | **true** |
| false | unknown | **false** | unknown |
| unknown | unknown | unknown | unknown |

Read the bold cells twice: sometimes you can decide *without* knowing everything. That is why TACET does not ask useless questions.

**Contradictions.** Each fact has a list of *readings*. `eval/4` tests the condition on every reading and collects the results. All true gives true, all false gives false, a mixture or an empty list gives unknown. So eGFR readings 12 and 24 still prove "below 30", but 21 and 88 do not.

**Floor and ceiling.** `verdict/3` is the worst rule that certainly applies. `ceiling/3` is the worst that might still apply. If they are equal, the verdict is *settled*.

**Which question first?** `question/5` takes every open rule, finds the unknown fact behind it, walks back to something you can measure (`root/4`: eGFR leads to creatinine) and adds up how far verdicts could move. Working backwards from a conclusion to the missing facts is called **abduction**.

**Exercises**
1. Add an invented drug `testdrug` in class `nsaid`. Which rules apply to it without writing any?
2. Change 30 to 35 in `metformin_severe`. Which test fails? Change it back.
3. Explain on paper why `false and unknown` is false.

---
## Days 6 to 9: Machine learning

**The question:** from facts that need no blood test, how likely is eGFR below 60? This is **binary classification**.

**The data:** NHANES, a real American health survey. `risk_data.py` joins ten files per cycle using each person's number (`SEQN`).

**Logistic regression** adds up evidence and turns the total into a probability:

&nbsp;&nbsp;&nbsp;score = b₀ + b₁·x₁ + b₂·x₂ + …  and  probability = 1 / (1 + e^(−score))

Because it is a sum, each input's share is exact. Those are the bars on the Consultation page. Age enters through a **spline**, a smooth curve, because risk rises faster after 60.

**Words to master**

| Word | Meaning | Where |
|---|---|---|
| Cross-validation | Train on 4/5, check on 1/5, five times | choosing the model |
| Temporal test | Test on people surveyed later | 2017–2020, 2021–2023 |
| AUC | Pick one person with low eGFR and one without. How often does the first get the higher risk? 0.5 is a coin flip | 0.888 and 0.866 |
| Calibration | When it says 20%, does it happen about 20 times in 100? Good overall, but too low for Black participants | Results page |
| Brier score | Average squared error of the probabilities. Lower is better | table |
| Data leakage | The answer sneaks into the inputs. Here: using creatinine | avoided |
| Imputation | Filling a missing input, here with the middle value | pipeline |
| Bootstrap | Resample people many times to see how much a number wobbles | intervals |

**The most important lesson.** Age alone already reaches 0.867. Our full model reaches 0.888. A student who reports only 0.888 looks good. One who reports both understands the problem.

**Why accuracy is useless here:** about 92% of people do not have a low eGFR. A model that always says "no" is 92% accurate and finds nobody.

**Joblib** saves the trained pipeline to a file, so the application loads it instead of training again. Only open Joblib files you trust: loading one can run code.

**Exercises**
1. Run `streamlit run ml_lab.py`. Compare stroke and low eGFR within one age band.
2. Remove `hypertension` from `FEATURES`, run `python -m tacet.risk_train` and compare the AUC. Put it back and train again.
3. Explain calibration to a friend without the word "probability".

---
## Days 10 to 12: RAG

A language model alone can invent. **Retrieval-augmented generation** first finds real passages, then answers from them.

1. **Chunk:** cut documents into passages.
2. **Embed:** turn each passage into 384 numbers. Similar meanings land close together.
3. **Search:** compare the question's numbers with every passage (*cosine similarity*). Also compare words (*BM25*), which rewards rare shared words. Merge both rankings.
4. **Generate:** a small model running on your computer picks source sentences by number and explains them.
5. **Verify:** drop any statement with a new number, a missing sentence or a different topic.

**A story worth telling at your defence.** First we asked the model to copy exact quotes. It reworded them, and the checker rejected everything. So we changed the design: the model returns a *sentence number*, and the program copies the quote. An error that cannot happen needs no checking.

A second one: when we let the model say "I cannot answer" first, it nearly always did. Making it **draft first and judge afterwards** solved it.

**Exercises**
1. Ask something the library cannot know. Which step stopped it: the similarity limit or the model?
2. In `rag.py`, change `MIN_SIMILARITY` to 0.7. What happens to good questions? Restore 0.45.
3. Stop Ollama and ask again. What changes?

---
## Days 13 and 14: how it fits together

Follow one click: `consult.js` sends JSON → `api.py` checks it → `symbolic.py` starts Prolog → `bridge.pl` loads the facts → `engine.pl` reasons → the answer comes back → `risk.py` adds an estimate *only if* eGFR is not known → the page draws it.

**The experiment** (`experiment.py`). We hid creatinine for 3,049 real people, then compared orders of testing. Our idea, risk × possible change, needed 1,169 tests to find 80% of the hidden problems. Plain risk needed 950. Our idea lost and we say so. What rules contribute is different: they prove that 735 people need no test at all.

**A bug found by looking.** All tests passed, but a screenshot showed spironolactone becoming *less* severe as kidneys got worse. The label is silent below eGFR 30, and our rules had treated silence as approval. We fixed the rule and wrote a test that checks every drug. Passing tests only prove what you thought of testing.

## You are ready when you can, without notes
- draw the architecture and say why the arrow from ML to rules is crossed out;
- write one Prolog rule and its formula;
- explain AUC, calibration and leakage with an example;
- explain why TACET sometimes says nothing, and why that is a feature;
- name three limits before the professor does.
