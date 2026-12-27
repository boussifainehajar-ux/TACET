// Builds docs/TACET_presentation.pptx from the measured results.  Usage: node scripts/build_slides.js <path to apply_theme.js>
const pptxgen = require("pptxgenjs"), fs = require("fs"), path = require("path");
const { applyTheme } = require(process.argv[2]);
const root = path.join(__dirname, ".."), rep = (n) => JSON.parse(fs.readFileSync(path.join(root, "reports", n + ".json")));
const ml = rep("ml_metrics"), ex = rep("integration_experiment"), rr = rep("rag_retrieval"), ra = rep("rag_answers");
const THEME = { name: "Tacet", headFontFace: "Arial", bodyFontFace: "Arial", colors: { dk1: "2B1533", lt1: "FFFFFF", dk2: "5F4E68", lt2: "EDF0F2", accent1: "6A2C91", accent2: "F2E34C", accent3: "E0702E", accent4: "1A8F7A", accent5: "8E1238", accent6: "A99BB2", hlink: "6A2C91", folHlink: "5F4E68" } };
const p = new pptxgen(); p.layout = "LAYOUT_WIDE"; p.theme = { headFontFace: "Arial", bodyFontFace: "Arial" }; p.title = "TACET";
const C = p.SchemeColor, pct = (v) => Math.round(v * 100) + "%";
const rest = (x, y, w, h, color) => [{ rect: { x, y, w: 0.05, h, fill: { color } } }, { rect: { x: x + w - 0.05, y, w: 0.05, h, fill: { color } } }, { rect: { x, y: y + h * 0.32, w, h: h * 0.36, fill: { color } } }];
p.defineSlideMaster({ title: "Dark", background: { color: C.text1 }, objects: [...rest(0.8, 1.1, 2.6, 0.62, C.accent2),
  { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.7, fontSize: 60, bold: true, color: C.background1, align: "left", valign: "top", margin: 0 }, text: "" } },
  { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 10.5, h: 2.2, fontSize: 24, color: C.background2, align: "left", valign: "top", margin: 0 }, text: "" } }] });
p.defineSlideMaster({ title: "Light", background: { color: C.background2 }, slideNumber: { x: 12.2, y: 6.95, w: 0.6, h: 0.3, fontSize: 11, color: C.text2, align: "right" }, objects: [...rest(0.6, 7.0, 0.55, 0.2, C.text1),
  { text: { text: "TACET, educational prototype", options: { x: 1.3, y: 6.95, w: 6, h: 0.3, fontSize: 11, color: C.text2, margin: 0 } } },
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 12.1, h: 0.95, fontSize: 34, bold: true, color: C.text1, align: "left", valign: "top", margin: 0 }, text: "" } }] });
const T = (s, t, x, y, w, h, o = {}) => s.addText(t, { x, y, w, h, fontSize: 18, color: C.text1, margin: 0, valign: "top", isTextBox: true, ...o });
const box = (s, x, y, w, h, color = C.background1) => s.addShape(p.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color }, line: { color, width: 0 } });
const light = (title, notes, section) => { const s = p.addSlide({ masterName: "Light", sectionTitle: section }); s.addText(title, { placeholder: "title" }); s.addNotes(notes); return s; };
const chart = { catAxisLabelColor: C.text1, valAxisLabelColor: C.text2, catAxisLabelFontSize: 14, valAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", dataLabelFontSize: 14, dataLabelColor: C.text1, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showValue: true, showLegend: false };

p.addSection({ title: "Problem and idea" });
let s = p.addSlide({ masterName: "Dark", sectionTitle: "Problem and idea" });
s.addText("TACET", { placeholder: "title" }); s.addText("Kidney-safe prescribing when the lab value is missing.\nRules, machine learning and retrieval that stay silent rather than guess.", { placeholder: "body" });
s.addNotes("In an orchestral score, tacet tells a musician to stay silent. The thick bar is the sign for that rest. Say who you are and that this is an educational prototype.");

s = light("The kidney result can be the missing piece", "Many medicines depend on kidney function. Tell Amina's story: she is fictional. The percentage comes from real NHANES participants, with one blood test each, so it is not a diagnosis of chronic kidney disease.", "Problem and idea");
box(s, 0.6, 1.7, 7.2, 4.8); T(s, [{ text: "Amina, 71, takes metformin, lisinopril and a diuretic, plus ibuprofen from the pharmacy.", options: { breakLine: true } }, { text: "Her creatinine is" }], 1, 2.1, 6.4, 2.3, { fontSize: 32, bold: true });
rest(1, 4.55, 2.6, 0.6, C.text1).forEach(({ rect }) => s.addShape(p.ShapeType.rect, { ...rect, line: { color: C.text1, width: 0 } }));
T(s, "Is that safe? The honest answer is “not known yet”.", 1, 5.6, 6.4, 0.5, { color: C.text2 });
T(s, pct(ex.awareness.never_told_survey_weighted), 8.4, 1.7, 4.3, 1.5, { fontSize: 88, bold: true, color: C.accent1 });
T(s, `of adults with a low eGFR who take a medicine TACET knows had never been told their kidneys were weak.`, 8.4, 3.4, 4.3, 1.8, { fontSize: 20 }); T(s, `${ex.awareness.low_egfr_on_known_drug} people, NHANES 2017–2020, one blood test each, survey-weighted`, 8.4, 5.5, 4.3, 0.7, { fontSize: 13, color: C.text2 });

s = light("Three kinds of AI, each with its own job", "Rules cannot say how likely a missing value is. A probability cannot prove a contraindication. Neither shows the source. Yellow means the module speaks. White means it stays silent.", "Problem and idea");
const cell = (text, on, bold) => ({ text, options: { fill: { color: on ? C.accent2 : C.background1 }, bold: !!bold, color: C.text1, fontSize: 16, valign: "middle", margin: 0.12 } });
s.addTable([["", "No kidney result", "Two results disagree", "Result is back", "Outside the library"].map((t) => cell(t, 0, 1)),
  [cell("Rules\nProlog", 0, 1), cell("Ask for creatinine", 1), cell("Refuse to pick a side", 1), cell("Verdict with proof", 1), cell("Silent", 0)],
  [cell("Risk\nMachine learning", 0, 1), cell("Estimate the chance", 1), cell("Offer a second clue", 1), cell("Silent: a measurement beats a guess", 0), cell("Silent", 0)],
  [cell("Sources\nRAG", 0, 1), cell("Quote the label", 1), cell("Quote the label", 1), cell("Answer with checked quotes", 1), cell("Silent: no source, no answer", 0)]],
  { x: 0.6, y: 1.7, w: 12.1, colW: [2.3, 2.45, 2.45, 2.45, 2.45], rowH: [0.7, 1.25, 1.25, 1.25], border: { type: "solid", pt: 1.5, color: C.text1 } });

p.addSection({ title: "How it works" });
s = light("Three modules, and ML never feeds the rules", "The key design decision is the missing arrow: the probability never enters the rule engine. Each module runs and is graded alone.", "How it works");
[["1. Rules", "SWI-Prolog", "45 rules, 32 medicines. Each rule carries a sentence from its FDA label", C.accent2], ["2. Risk", "scikit-learn, Joblib, Streamlit", "Chance that eGFR is below 60. Trained on 10,855 adults", C.background1], ["3. Sources", "Embeddings, BM25, local language model", "32 FDA labels and 16 NIDDK pages, 2,080 passages", C.background1]].forEach(([a, b, c, f], i) => { const x = 0.6 + i * 4.15; box(s, x, 3.2, 3.8, 3.1, f); T(s, a, x + 0.3, 3.5, 3.2, 0.5, { fontSize: 24, bold: true }); T(s, b, x + 0.3, 4.05, 3.2, 0.6, { fontSize: 15, color: C.text2 }); T(s, c, x + 0.3, 4.8, 3.2, 1.3, { fontSize: 17 }); s.addShape(p.ShapeType.line, { x: x + 1.9, y: 2.55, w: 0, h: 0.6, line: { color: C.text1, width: 2, beginArrowType: "triangle", endArrowType: "triangle" } }); });
box(s, 0.6, 1.65, 12.1, 0.85, C.text1); T(s, "Web interface and FastAPI server", 0.6, 1.65, 12.1, 0.85, { align: "center", valign: "middle", color: C.background1, bold: true, fontSize: 20 });

s = light("Prolog: a rule is logic, plus the sentence it came from", "Read the formula aloud. Then the truth table: false and unknown is false, so sometimes we can decide without knowing everything. That is why TACET does not ask useless questions.", "How it works");
box(s, 0.6, 1.65, 7.3, 2.75, C.text1); T(s, "rule(metformin_severe, [metformin],\n     renal(egfr, 30), contraindicated,\n     'Metformin is contraindicated ...',\n     explicit,\n     source('fda-metformin', '...')).", 0.9, 1.9, 6.9, 2.3, { fontFace: "Courier New", fontSize: 18, color: C.background1 });
T(s, "∀p ( takes(p, metformin) ∧ (eGFR(p) < 30 ∨ dialysis(p))\n     → contraindicated(p, metformin) )", 0.6, 4.75, 7.3, 0.9, { fontSize: 18, bold: true }); T(s, "A test checks that every quote exists word for word in the label.", 0.6, 5.95, 7.3, 0.5, { color: C.text2 });
const tc = (t, o = {}) => ({ text: t, options: { fontSize: 14, margin: 0.03, align: "center", valign: "middle", color: C.text1, fill: { color: C.background1 }, ...o } }), h = { bold: true }, y = { fill: { color: C.accent2 }, bold: true };
s.addTable([[tc("A", h), tc("B", h), tc("A and B", h), tc("A or B", h)], [tc("true"), tc("unknown"), tc("unknown"), tc("true", y)], [tc("false"), tc("unknown"), tc("false", y), tc("unknown")], [tc("unknown"), tc("unknown"), tc("unknown"), tc("unknown")]], { x: 8.3, y: 1.65, w: 4.4, colW: [1.1, 1.1, 1.1, 1.1], rowH: 0.68, border: { type: "solid", pt: 1, color: C.text1 } });
T(s, "Three truth values. A missing value never counts as “no problem”, yet some conclusions hold without it.", 8.3, 4.75, 4.4, 1.6);

s = light("A record that contradicts itself is not resolved silently", "Karim is fictional. The file says eGFR 88 but his creatinine gives 21. The engine keeps both readings, and accepts only what holds under each of them.", "How it works");
s.addImage({ path: path.join(root, "docs/screenshots/slide-karim.png"), x: 0.6, y: 1.65, w: 7.4, h: 4.95, altText: "Consultation page showing the contradiction in Karim's record" });
[["Keep both readings", "88 on file, 21 computed from creatinine"], ["Test every rule on each", "“Below 30” is true for one and false for the other"], ["Ask, do not choose", "“Check the eGFR again”"]].forEach(([a, b], i) => { T(s, a, 8.5, 1.8 + i * 1.6, 4.2, 0.45, { fontSize: 22, bold: true }); T(s, b, 8.5, 2.3 + i * 1.6, 4.2, 0.8, { color: C.text2 }); });

const t1 = ml.test["2017-2020"], t2 = ml.test["2021-2023"], names = ["Age only", "Logistic regression", "Random forest", "Gradient boosting"];
s = light("A simple model was enough; age does most of it", `Trained on 2013 to 2016, tested once on later years. Always give the age-only baseline: the gain is ${t1.gain_over_age_only.auc.toFixed(3)} AUC.  The axis starts at 0.80, so say it aloud. Within age 65+ the AUC is only ${t1.subgroups["Age 65+"].auc.toFixed(2)}. The model underestimates risk for Black participants: say this before anyone asks.`, "How it works");
s.addChart(p.charts.BAR, [{ name: "2017–2020", labels: names, values: names.map((n) => t1.models[n].auc) }, { name: "2021–2023", labels: names, values: names.map((n) => t2.models[n].auc) }], { x: 0.6, y: 1.6, w: 7.8, h: 4.9, ...chart, chartColors: [C.accent1, C.accent6], valAxisMinVal: 0.8, valAxisMaxVal: 0.9, dataLabelFormatCode: "0.000", valAxisLabelFormatCode: "0.00", showLegend: true, legendPos: "b", legendFontSize: 13, legendFontFace: "+mn-lt", showTitle: true, title: "AUC on later, unseen people (axis starts at 0.80)", titleFontSize: 14, titleFontFace: "+mn-lt", titleColor: C.text1 });
[["24,616 adults", "from the public NHANES survey, 13 inputs, no blood test"], ["Logistic regression", "as good as the tree models, and exactly explainable"], ["Not equally right for all", `Black participants: ${(t1.subgroups.Black.mean_predicted * 100).toFixed(1)}% predicted, ${(t1.subgroups.Black.observed * 100).toFixed(1)}% observed`]].forEach(([a, b], i) => { T(s, a, 8.9, 1.8 + i * 1.6, 3.8, 0.45, { fontSize: 22, bold: true }); T(s, b, 8.9, 2.3 + i * 1.6, 3.8, 0.8, { color: C.text2 }); });

s = light("RAG: the model picks sentences, never writes quotes", "Tell the story. First the model reworded its quotes and the checker rejected them all. So now it returns a sentence number and the program copies the quote.", "How it works");
["Search by meaning and words", "Stop if nothing is close", "Number the source sentences", "Model picks and explains", "Check each statement"].forEach((t, i) => { const x = 0.6 + i * 2.46; box(s, x, 1.7, 2.2, 1.75, i === 1 || i === 4 ? C.accent2 : C.background1); T(s, String(i + 1), x + 0.2, 1.85, 1, 0.45, { fontSize: 22, bold: true }); T(s, t, x + 0.2, 2.4, 1.85, 0.95, { fontSize: 16 }); });
[[`${rr.modes.hybrid["hit@5"]}/${rr.questions}`, "questions with a correct passage in the first five"], [`${ra.answered_citing_a_relevant_passage}/${ra.answerable}`, "answered with a correct passage cited"], [`${ra.stayed_silent}/${ra.unanswerable}`, "silent when the library has no answer"]].forEach(([a, b], i) => { T(s, a, 0.6 + i * 4.15, 4.1, 3.8, 1, { fontSize: 54, bold: true, color: C.accent1 }); T(s, b, 0.6 + i * 4.15, 5.15, 3.6, 0.8, { fontSize: 17 }); });
T(s, `Our own 40 questions, also used while tuning, so these scores are optimistic. Model: ${ra.model}, running locally.`, 0.6, 6.2, 12, 0.4, { fontSize: 13, color: C.text2 });

p.addSection({ title: "Evidence" });
s = light("Our main idea lost to a simpler one", "This is the strongest slide for a scientific audience. We expected risk times possible change to win. It did not. The model is not proven better than oldest first: the intervals overlap.", "Evidence");
const st = ex.strategies, rows = [["Risk model", st["ML only: highest risk"].tests_for_80pct], ["Oldest first", st["Age, oldest first"].tests_for_80pct], ["Rules × risk (our idea)", st["Rules and ML: risk x possible change"].tests_for_80pct], ["Rules only", st["Rules only: largest possible change"].tests_for_80pct], ["Random", ex.random_tests_for_80pct]].reverse();
s.addChart(p.charts.BAR, [{ name: "Tests", labels: rows.map((r) => r[0]), values: rows.map((r) => r[1]) }], { x: 0.6, y: 1.6, w: 7.8, h: 4.9, ...chart, barDir: "bar", chartColors: [C.accent1], barGapWidthPct: 45, valAxisHidden: true, valAxisMinVal: 0, dataLabelFormatCode: "#,##0", showTitle: true, title: "Blood tests needed to find 80% of hidden problems", titleFontSize: 14, titleFontFace: "+mn-lt", titleColor: C.text1 });
[[`${ex.people_on_a_known_drug.toLocaleString("en")} real people`, "creatinine hidden, then revealed"], [`${pct(ex.verdict_already_settled / ex.people_on_a_known_drug)} need no test`, "the rules prove their verdicts cannot change"], ["Not proven better", "than testing the oldest first: 95% intervals overlap"]].forEach(([a, b], i) => { T(s, a, 8.9, 1.8 + i * 1.6, 3.8, 0.45, { fontSize: 22, bold: true }); T(s, b, 8.9, 2.3 + i * 1.6, 3.8, 0.8, { color: C.text2 }); });

s = light("Tests passed, and a screenshot still found a bug", "Spironolactone became less severe as kidneys got worse. The label is silent below 30 and our rules read silence as approval. We fixed it and now test every drug.", "Evidence");
const strip = (label, parts, yy) => { T(s, label, 0.6, yy, 2, 0.6, { valign: "middle", bold: true }); parts.forEach(([t, w, x, c]) => { s.addShape(p.ShapeType.rect, { x, y: yy, w, h: 0.75, fill: { color: c }, line: { color: C.text1, width: 1 } }); T(s, t, x, yy, w, 0.75, { align: "center", valign: "middle", fontSize: 16 }); }); };
T(s, "Spironolactone with lisinopril, as kidney function falls", 0.6, 1.65, 9, 0.4, { color: C.text2 });
strip("Before", [["Monitor", 4, 2.6, C.background1], ["Adjust", 2, 6.6, C.accent3], ["Monitor", 4.1, 8.6, C.background1]], 2.2); strip("After", [["Monitor", 4, 2.6, C.background1], ["Adjust", 6.1, 6.6, C.accent3]], 3.2);
T(s, "eGFR 50", 6.1, 4.02, 1, 0.3, { fontSize: 13, align: "center" }); T(s, "eGFR 30", 8.1, 4.02, 1, 0.3, { fontSize: 13, align: "center" });
[["Settled stays settled", "400 random patients: hiding facts never led to a wrong certain verdict"], ["Never softer", "no drug’s verdict improves as kidneys get worse"], ["Every quote is real", "each of the 45 rules is matched to its label"]].forEach(([a, b], i) => { const x = 0.6 + i * 4.15; box(s, x, 4.7, 3.8, 1.75); T(s, a, x + 0.25, 4.9, 3.3, 0.4, { fontSize: 19, bold: true }); T(s, b, x + 0.25, 5.4, 3.3, 0.9, { fontSize: 15, color: C.text2 }); });

s = light("What it cannot do, and what comes next", "Name the limits before anyone else does. The first next step is not technical: a pharmacist must review the rules.", "Evidence");
box(s, 0.6, 1.65, 5.85, 4.8); box(s, 6.85, 1.65, 5.85, 4.8, C.accent2);
const list = (items) => items.map((t, i) => ({ text: t, options: { bullet: true, paraSpaceAfter: 10, breakLine: i < items.length - 1 } }));
T(s, "Limits", 0.95, 1.9, 5, 0.5, { fontSize: 24, bold: true }); T(s, list(["Not clinically validated", "32 medicines, adults, American labels", "Risk is underestimated for Black participants", "11 thresholds are our reading of vague words", "RAG tested on our own 40 questions"]), 0.95, 2.6, 5.2, 3.6);
T(s, "Next", 7.2, 1.9, 5, 0.5, { fontSize: 24, bold: true }); T(s, list(["Rule review by a pharmacist or nephrologist", "Local labels, and French", "Age and trend of lab results", "Import from hospital records (FHIR)", "Independent questions and a user study"]), 7.2, 2.6, 5.2, 3.6);

s = p.addSlide({ masterName: "Dark", sectionTitle: "Evidence" }); s.addText("Let us fill the gap", { placeholder: "title" }); s.addText("Live demonstration: drag the slider, open Karim’s record, then try to beat the model at triage.", { placeholder: "body" });
s.addNotes("Follow docs/05_DEMO.md. If the computer fails, use the screenshots.");
const out = path.join(root, "docs/TACET_presentation.pptx"); p.writeFile({ fileName: out }).then(() => applyTheme(out, THEME)).then(() => console.log("written"));
