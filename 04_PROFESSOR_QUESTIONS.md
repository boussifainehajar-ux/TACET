# Questions your professor might ask

Learn the ideas, not the sentences.

## General
**Did you do this yourself?** Answer truthfully, and follow your school's rules on AI tools. The project was built with an AI assistant (Claude Code). You directed it, studied it and can explain it. If your school asks for a declaration, make one.

**What is new here?** Not the parts: logic with missing facts, kidney risk models and medical RAG all exist, and we cite them. The combination and its rule are our contribution: each part speaks only when it has grounds to, and the whole is tested on real people.

**Why one project for three subjects?** One question needs all three. Each module still runs and can be graded alone.

**Could a hospital use it?** No. It is not validated, covers 32 drugs, and uses American labels.

**What did not work?** Combining risk with the size of the possible change did worse than risk alone. See the Results page.

## Prolog and logic
**Why Prolog and not `if` statements in Python?** Rules are data, separate from the reasoning. One engine gives verdicts, proofs, open questions and hypothetical runs from the same rules. With `if` statements, each of those would be extra code.

**Forward or backward chaining?** Prolog proves goals backwards: it starts from a finding and looks for facts that support it. We also work back from an *unknown* result to the fact that would settle it, which is abductive.

**What is negation as failure, and why is it dangerous here?** Prolog treats what it cannot prove as false. For a missing lab value that would mean "no problem". So we represent `unknown` explicitly. We keep a default for dialysis only, and show it as an assumption.

**Why not probabilities or certainty factors as in MYCIN?** A label threshold is a rule, not a degree of belief. We keep the probability in a separate module, so nobody mistakes an estimate for a finding.

**What happens with contradictory facts in classical logic?** Everything follows from a contradiction (*ex falso quodlibet*). We never assert both as true: we keep them as rival readings and accept only what holds under each.

**How do you know the engine is right?** Threshold tests on both sides of a limit, a comparison of the Prolog and Python formulas, a test that verdicts never soften as kidneys worsen, and 400 random patients showing that a settled verdict never changes when hidden facts are revealed.

**How do you know the rules are right?** A test checks that each quote really is in its label. Whether we *interpreted* it correctly needs a pharmacist. 11 rules are marked as interpreted.

## Machine learning
**Why logistic regression?** It was as good as random forest and gradient boosting in cross-validation, it is calibrated, and its explanations are exact.

**Your AUC is 0.89. Is that good?** Good, but age alone gives 0.87. Within people aged 65 and over it is only 0.71.

**Why not use creatinine as an input?** The target is computed from it. That is leakage.

**Why split by time and not at random?** It imitates real use: train on the past, apply to later people.

**Is an eGFR below 60 the same as chronic kidney disease?** No. That needs evidence for at least three months. We had one measurement, so we say "low eGFR".

**Is it fair?** No, not fully, and we measured it. Ranking is similar across groups (AUC 0.88 to 0.91 in 2017–2020). But the percentages are too low for Black participants: 7.2% predicted, 11.7% observed, and 7.5% against 12.5% in 2021–2023. They would be tested too late if someone relied on the model. Ethnicity is not an input. Correcting this needs more than adding it as one, because that raises its own ethical questions. This is also a reason why the estimate never becomes a fact for the rules.

**Is the gain over "oldest first" significant?** We cannot claim it. 950 against 988 tests, with overlapping intervals.

## RAG
**What is an embedding?** A list of numbers that represents meaning, so that similar texts are close.

**Why two kinds of search?** Meaning finds paraphrases, words find exact terms such as drug names. Together they put a correct passage first more often: 21 of 30, against 16 and 14.

**How do you prevent hallucination?** We reduce it. The quote is copied by the program, new numbers are rejected, and the topic must match. A reversed meaning can still pass, which is why the quote is shown beside each claim.

**Why no vector database?** 2,080 passages are searched in milliseconds in memory.

**Why a small local model?** Free, private and offline. A larger model would write better but would not change the principle.

**What did it score?** 26 of 30 questions were answered with a correct passage cited, 3 with another passage, and 1 was wrongly refused. All 10 questions outside the library were refused. The checker removed no statement in that run, so its value is shown only by the unit tests.

**Is your evaluation reliable?** It is small, 40 questions, written by us and used during tuning. So it is optimistic. An independent question set is on the roadmap.

## Ethics and data
**Is patient data used?** The demo patients are invented. Triage uses anonymous public survey records.

**What is the biggest danger?** Someone reading "no rule applies" as "safe". The interface repeats that it is not.
