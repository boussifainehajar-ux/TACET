import { $, api, esc, pretty, showError } from "./common.js";
const COLORS = ["var(--c1)", "var(--c2)", "var(--c3)", "var(--c4)"], pct = (v) => Math.round(v * 100) + "%";
const tip = document.body.appendChild(Object.assign(document.createElement("div"), { className: "tip", hidden: true }));
const table = (head, rows) => `<div class="scroll"><table class="data"><thead><tr>${head.map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;

/* Line chart with a crosshair, one axis each way, and its data as a table underneath. */
function lines(el, { series, x, y, xmax = 1, ymax = 1, ymin = 0, dots = false, diagonal = false, fmt = pct }) {
  const W = 600, H = 380, L = 52, B = 46, T = 12, R = 22;
  const X = (v) => L + (v / xmax) * (W - L - R), Y = (v) => T + (1 - (v - ymin) / (ymax - ymin)) * (H - T - B);
  const ticks = [0, 1, 2, 3, 4].map((i) => i / 4);
  el.innerHTML += `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`${y} against ${x}. Values in the table below.`)}">
    ${ticks.map((t) => `<line class="grid" x1="${L}" x2="${W - R}" y1="${Y(ymin + t * (ymax - ymin))}" y2="${Y(ymin + t * (ymax - ymin))}"/><text x="${L - 8}" y="${Y(ymin + t * (ymax - ymin)) + 4}" text-anchor="end">${fmt(ymin + t * (ymax - ymin))}</text><text x="${X(t * xmax)}" y="${H - B + 20}" text-anchor="middle">${pct(t * xmax)}</text>`).join("")}
    ${diagonal ? `<line x1="${X(0)}" y1="${Y(0)}" x2="${X(Math.min(xmax, ymax))}" y2="${Y(Math.min(xmax, ymax))}" stroke="var(--ink-3)" stroke-dasharray="4 5"/>` : ""}
    ${series.map((s, i) => `<polyline fill="none" stroke="${COLORS[i]}" stroke-width="2.5" stroke-linejoin="round" points="${s.points.map(([a, b]) => `${X(a)},${Y(b)}`).join(" ")}"/>${dots ? s.points.map(([a, b]) => `<circle cx="${X(a)}" cy="${Y(b)}" r="4.5" fill="${COLORS[i]}" stroke="#fff" stroke-width="2"/>`).join("") : ""}`).join("")}
    <line class="axisline cross" y1="${T}" y2="${H - B}" visibility="hidden"/>
    <text x="${(W + L) / 2}" y="${H - 4}" text-anchor="middle">${esc(x)}</text></svg>
    <p class="legend">${series.map((s, i) => `<span><i style="background:${COLORS[i]}"></i>${esc(s.name)}</span>`).join("")}${diagonal ? `<span class="muted">Dashed: ${diagonal}</span>` : ""}</p>
    <details><summary>Show the data</summary>${table(["Series", x, y], series.flatMap((s) => s.points.filter((_, i) => i % Math.ceil(s.points.length / 12) === 0).map(([a, b]) => [s.name, (a * 100).toFixed(1) + "%", fmt(b)])))}</details>`;
  const svg = $("svg", el), cross = $(".cross", el);
  svg.onpointermove = (e) => {
    const box = svg.getBoundingClientRect(), v = Math.min(xmax, Math.max(0, (((e.clientX - box.left) / box.width) * W - L) / (W - L - R) * xmax));
    cross.setAttribute("visibility", "visible"); cross.setAttribute("x1", X(v)); cross.setAttribute("x2", X(v));
    tip.hidden = false; tip.style.left = Math.min(e.clientX + 14, innerWidth - 250) + "px"; tip.style.top = e.clientY + 14 + "px";
    tip.innerHTML = `${esc(x)}: ${pct(v)}<br>` + series.map((s) => { const p = s.points.reduce((a, b) => (Math.abs(b[0] - v) < Math.abs(a[0] - v) ? b : a)); return `${esc(s.name)}: <b>${fmt(p[1])}</b>`; }).join("<br>");
  };
  svg.onpointerleave = () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); };
}
/* Horizontal bars with optional interval. */
function bars(el, rows, { min = 0, max = 1, fmt = pct, note = "" } = {}) {
  const at = (v) => ((v - min) / (max - min)) * 100;
  el.innerHTML += `<div class="effects" style="margin-top:1.2rem">${rows.map((r) => `<div><span>${esc(r.name)}</span><span style="display:grid;grid-template-columns:1fr 6.5rem;gap:.7rem;align-items:center"><span style="position:relative;height:18px;background:#eceef1;border-radius:4px"><i style="position:absolute;inset:0 auto 0 0;width:${at(r.value)}%;background:${r.strong ? "var(--c1)" : "#a99bb2"};border-radius:4px"></i>${r.ci ? `<i style="position:absolute;top:8px;height:2px;left:${at(r.ci[0])}%;width:${at(r.ci[1]) - at(r.ci[0])}%;background:var(--ink)"></i>` : ""}</span><b>${fmt(r.value)}${r.extra ? ` <span class="muted small" style="font-weight:400">${esc(r.extra)}</span>` : ""}</b></span></div>`).join("")}</div>${note ? `<p class="small muted" style="margin-top:.8rem">${note}</p>` : ""}`;
}
const zip = (a, b) => a.map((v, i) => [v, b[i]]), f3 = (v) => v.toFixed(3);

api("reports").then(({ ml_metrics: m, integration_experiment: x, rag_retrieval: rr, rag_answers: ra }) => {
  $("#charts").innerHTML = ["together", "ml", "rag"].map((id) => `<section id="${id}" style="margin-top:3.2rem"></section>`).join("");
  const add = (sec, title, text, wide) => { const c = Object.assign(document.createElement("article"), { className: `card chart${wide ? " wide" : ""}` }); c.innerHTML = `<h3>${title}</h3><p class="muted">${text}</p>`; $(`#${sec} .charts`).append(c); return c; };
  const head = (sec, title, text) => { $(`#${sec}`).innerHTML = `<h2>${title}</h2><p class="lead">${text}</p><div class="charts"></div>`; };
  const s = x.strategies, ml = s["ML only: highest risk"], age = s["Age, oldest first"], both = s["Rules and ML: risk x possible change"], rules = s["Rules only: largest possible change"];

  head("together", "Do the modules help each other?", `We hid the creatinine of ${x.people_on_a_known_drug.toLocaleString("en")} real people who take a medicine TACET knows, then asked who should be tested first to uncover the ${x.hidden_alerts} people whose verdict changes once the value is known.`);
  lines(add("together", "Finding hidden problems", "The faster a line climbs, the fewer blood tests are needed."), {
    series: [["Model risk", ml], ["Oldest first", age], ["Rules × risk", both], ["Rules only", rules]].map(([name, v]) => ({ name, points: [[0, 0], ...zip(v.curve.tested, v.curve.found)] })), x: "Share of people tested", y: "Hidden problems found", diagonal: "random order" });
  const c = add("together", "Tests needed to find 80% of them", "Shorter is better. Black lines are 95% bootstrap intervals.");
  bars(c, [["Model risk", ml, 1], ["Oldest first", age], ["Rules × risk", both], ["Rules only", rules]].map(([name, v, strong]) => ({ name, value: v.share_of_people, ci: v.ci95, strong, extra: `${v.tests_for_80pct} tests` })).concat([{ name: "Random order", value: x.random_tests_for_80pct / x.open_without_creatinine, extra: `${x.random_tests_for_80pct} tests` }]));
  c.innerHTML += `<div class="plain" style="margin-top:1.3rem"><p><b>What we expected and did not get.</b> Multiplying risk by the size of the possible change was our main idea. It did worse than risk alone, so the application does not use it.</p><p style="margin-top:.7rem"><b>What the rules do add.</b> They prove that ${x.verdict_already_settled} of ${x.people_on_a_known_drug.toLocaleString("en")} people (${pct(x.verdict_already_settled / x.people_on_a_known_drug)}) need no kidney test for these verdicts. None of them had a hidden problem.</p><p style="margin-top:.7rem"><b>Be careful.</b> The model is only slightly ahead of “oldest first” and the intervals overlap.</p></div>`;

  const T = m.test, a = T["2017-2020"], b = T["2021-2023"], cv = m.cross_validation;
  head("ml", "The risk model", `Trained on ${m.train_n.toLocaleString("en")} adults from 2013–2016. Tested once on people surveyed later, whom it had never seen. The target is an eGFR below 60.`);
  const names = Object.keys(a.models), cmp = add("ml", "Four candidates", `${esc(m.chosen)} was chosen by cross-validation before looking at the test years. Simple also means every explanation is exact.`, true);
  cmp.innerHTML += table(["Model", "AUC in training folds", "AUC 2017–2020", "95% interval", "AUC 2021–2023", "95% interval", "Brier 2021–2023"], names.map((n) => [n + (n === m.chosen ? " (chosen)" : ""), f3(cv[n].auc), f3(a.models[n].auc), a.models[n].auc_ci95.map(f3).join(" to "), f3(b.models[n].auc), b.models[n].auc_ci95.map(f3).join(" to "), f3(b.models[n].brier)]))
    + `<p style="margin-top:1rem">Age alone is a strong predictor. The full model adds ${f3(a.gain_over_age_only.auc)} AUC in 2017–2020 (95% interval ${a.gain_over_age_only.ci95.map(f3).join(" to ")}): a real gain, but a small one.</p>`;
  lines(add("ml", "Can it rank people?", "ROC curve: true alarms against false alarms at every cut-off."), { series: [["2017–2020", a], ["2021–2023", b]].map(([name, t]) => ({ name, points: zip(t.roc.fpr, t.roc.tpr) })), x: "False alarm rate", y: "Low eGFR found", diagonal: "guessing" });
  lines(add("ml", "Can its percentages be trusted?", "Calibration: when it says 20%, about 20 in 100 should have a low eGFR."), { series: [["2017–2020", a], ["2021–2023", b]].map(([name, t]) => ({ name, points: zip(t.calibration.predicted, t.calibration.observed) })), x: "Predicted risk", y: "Observed share", xmax: 0.4, ymax: 0.4, dots: true, diagonal: "perfect" });
  bars(add("ml", "Does it work equally well for everyone?", "AUC by group, 2017–2020. 0.5 is guessing."), Object.entries(a.subgroups).map(([name, g]) => ({ name, value: g.auc, ci: g.auc_ci95, extra: `n ${g.n}` })), { min: 0.5, fmt: (v) => v.toFixed(2), note: "Much weaker within a single age band, because age does most of the work." });
  add("ml", "Are its percentages right for every group?", "Average predicted risk against what was really observed. The two should match.").innerHTML += table(["Group", "Predicted 2017–2020", "Observed", "Predicted 2021–2023", "Observed"], Object.keys(a.subgroups).map((g) => [g, ...[a, b].flatMap((t) => [t.subgroups[g].mean_predicted, t.subgroups[g].observed].map((v) => (v * 100).toFixed(1) + "%"))]))
    + `<p style="margin-top:1rem"><b>A real weakness.</b> For Black participants the model predicts ${(a.subgroups.Black.mean_predicted * 100).toFixed(1)}% and ${(a.subgroups.Black.observed * 100).toFixed(1)}% had a low eGFR. The same gap appears in the later years. Ethnicity is not an input, and the model should not be used to decide who gets a test.</p>`;
  bars(add("ml", "What drives it?", "How much AUC is lost when one input is shuffled."), Object.entries(m.importance).slice(0, 8).map(([k, v]) => ({ name: { dbp: "diastolic pressure", sbp: "systolic pressure", bmi: "body mass index", female: "sex" }[k] || pretty(k), value: Math.max(0, v) })), { max: 0.3, fmt: f3 });

  head("rag", "The library", `${rr.questions} questions the library can answer and ${rr.similarity.answerable ? rr.similarity.unanswerable.length : 10} it cannot. The questions were written by us, and also used while tuning the search, so read these scores as optimistic.`);
  const r1 = add("rag", "Finding the right passage", "How often a correct passage appears in the first five results.");
  bars(r1, [["Meaning and words", "hybrid", 1], ["Meaning only", "vector"], ["Words only", "keyword"]].map(([name, k, strong]) => ({ name, strong, value: rr.modes[k]["hit@5"] / rr.questions, extra: `${rr.modes[k]["hit@5"]}/${rr.questions}` })));
  r1.innerHTML += table(["Search", "Right at first place", "In the first five", "MRR@10"], [["Meaning and words", "hybrid"], ["Meaning only", "vector"], ["Words only", "keyword"]].map(([n, k]) => [n, `${rr.modes[k]["hit@1"]}/${rr.questions}`, `${rr.modes[k]["hit@5"]}/${rr.questions}`, f3(rr.modes[k]["mrr@10"])]));
  const r2 = add("rag", "Answering, or staying silent", ra ? `Measured with ${esc(ra.model)} running locally.` : "Run python -m tacet.rag_eval answers to fill this in.");
  if (ra) { bars(r2, [{ name: "Answered, and cites a correct passage", value: ra.answered_citing_a_relevant_passage / ra.answerable, extra: `${ra.answered_citing_a_relevant_passage}/${ra.answerable}`, strong: 1 }, { name: "Answered at all", value: ra.answered / ra.answerable, extra: `${ra.answered}/${ra.answerable}` }, { name: "Silent when it should be", value: ra.stayed_silent / ra.unanswerable, extra: `${ra.stayed_silent}/${ra.unanswerable}`, strong: 1 }]);
    r2.innerHTML += `<p style="margin-top:1rem">${ra.statements_shown} statements were shown and ${ra.statements_rejected_by_the_checker} were removed by the checker. Median time ${Math.round(ra.median_seconds)} seconds on a 4-core machine without a graphics card.</p>`; }
}).catch((e) => showError($("#charts"), e));
