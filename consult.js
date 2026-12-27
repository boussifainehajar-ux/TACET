import { $, api, esc, pretty, sev, rest, showError, WORDS } from "./common.js";
const YN = [["yes", "Yes"], ["no", "No"]];
const FACTS = [["age", "Age", "years"], ["sex", "Sex", [["female", "Female"], ["male", "Male"]]], ["weight", "Weight", "kg"], ["creatinine", "Creatinine", "unit"], ["egfr", "eGFR on file", "mL/min"], ["potassium", "Potassium", "mmol/L"]];
const YESNO = [["diabetes", "Diabetes"], ["heart_failure", "Heart failure"], ["pregnant", "Pregnant"], ["dialysis", "On dialysis"], ["otc_nsaid", "Pharmacy ibuprofen or naproxen"]];
const EXTRA = [["sbp", "Systolic pressure", "mmHg"], ["dbp", "Diastolic pressure", "mmHg"], ["bmi", "Body mass index", "kg/m²"], ["waist", "Waist", "cm"], ["hypertension", "Told: high blood pressure", YN], ["cholesterol", "Told: high cholesterol", YN], ["heart_disease", "Told: heart disease", YN], ["stroke", "Told: stroke", YN], ["smoker", "Smoked 100+ cigarettes", YN]];
const LIMITS = { age: [0, 120], weight: [0, 5000], creatinine: [0, 5000], egfr: [0, 5000], potassium: [0, 5000], sbp: [60, 260], dbp: [30, 160], bmi: [10, 90], waist: [40, 200] };
let state = { facts: {}, risk: {}, drugs: [] }, unit = localStorage.unit || "mg/dL", drugs = [], cases = [], ticket = 0, timer;
const store = (k) => (EXTRA.some(([f]) => f === k) ? state.risk : state.facts);
const toShown = (k, v) => (k === "creatinine" && unit === "µmol/L" && v != null ? Math.round(v * 88.4) : v);

function field([key, label, kind]) {
  const v = store(key)[key];
  if (Array.isArray(kind)) return `<div class="field"><label for="f-${key}">${label}</label><select id="f-${key}" name="${key}" class="${v ? "" : "empty"}"><option value="">Unknown</option>${kind.map(([a, b]) => `<option value="${a}" ${v === a ? "selected" : ""}>${b}</option>`).join("")}</select></div>`;
  const [lo, hi] = LIMITS[key];
  return `<div class="field"><label for="f-${key}">${label} ${key === "creatinine" ? `<button type="button" class="chip small" id="unit" title="Change unit">${unit}</button>` : `<span class="muted small">${kind}</span>`}</label><input id="f-${key}" name="${key}" type="number" inputmode="decimal" step="any" min="${lo}" max="${hi}" placeholder="Unknown" value="${toShown(key, v) ?? ""}"></div>`;
}
function drawForm() {
  const open = $("#extra")?.open;
  $("#record").innerHTML = `<fieldset><legend>Medicines</legend><div class="chips">${state.drugs.map((d) => `<button type="button" class="chip med" data-remove="${esc(d)}" aria-label="Remove ${esc(pretty(d))}">${esc(pretty(d))} <span aria-hidden="true">×</span></button>`).join("") || `<span class="muted">None yet</span>`}</div>
    <div class="add"><label class="sr" for="add">Add a medicine</label><input id="add" list="druglist" placeholder="Add a medicine"><button type="button" class="btn" id="addbtn">Add</button></div><datalist id="druglist">${drugs.map((d) => `<option value="${pretty(d.drug)}">`).join("")}</datalist></fieldset>
    <fieldset><legend>Measurements</legend>${FACTS.map(field).join("")}</fieldset><fieldset><legend>Situation</legend>${YESNO.map(([k, l]) => field([k, l, YN])).join("")}</fieldset>
    <details id="extra" ${open ? "open" : ""}><summary>More details for the risk estimate</summary>${EXTRA.map(field).join("")}</details>`;
}
function change(e) {
  const { name, value } = e.target;
  if (!name) return;
  const number = e.target.type === "number";
  if (number && !e.target.validity.valid) return;
  let v = value === "" ? undefined : number ? +value : value;
  if (name === "creatinine" && v && unit === "µmol/L") v = +(v / 88.4).toFixed(3);
  store(name)[name] = v;
  if (e.target.tagName === "SELECT") e.target.classList.toggle("empty", !value);
  clearTimeout(timer); timer = setTimeout(run, 300);
}
function addDrug() {
  const v = $("#add").value.trim().toLowerCase().replace(/[^a-z0-9 _-]/g, "");
  if (v.length < 2) return;
  const d = drugs.find((x) => pretty(x.drug) === v)?.drug || v;
  if (!state.drugs.includes(d)) state.drugs.push(d);
  drawForm(); $("#add").focus(); run();
}

const OPS = { lt: "below", le: "at or below", ge: "at or above", is: "is" };
const reading = (r) => `${r.value} <span class="muted">(${esc(r.detail || "on record")})</span>`;
const because = (b) => `<li>${esc(b.label)} ${OPS[b.op]} ${b.value}: <b>${b.truth === true ? "yes" : b.truth === false ? "no" : "unknown"}</b>, ${b.readings.length ? "from " + b.readings.map(reading).join(" and ") : "no value on record"}</li>`;
const finding = (f) => `<div class="finding"><h3>${esc(f.message)}</h3><p>${f.truth === true ? sev(f.severity) : f.truth === false ? `<span class="sev sev0">Checked: does not apply</span>` : `<span class="sev sevq">Open: ${WORDS[f.severity].toLowerCase()} if it applies</span>`}</p>
  <ul class="small">${f.because.map(because).join("") || `<li>${f.drugs.map(pretty).map(esc).join(" + ")} on the same list</li>`}</ul><blockquote>… ${esc(f.quote)} …</blockquote>
  <p class="src">${esc(f.doc.replace("fda-", "FDA label: ").replaceAll("_", " "))}. ${f.basis === "explicit" ? "The label states this condition." : "The label uses words, not a number: the threshold or grouping is our reading."}</p></div>`;

function drugRow(d, all) {
  const mine = all.filter((f) => f.drugs.includes(d.drug)).sort((a, b) => (b.truth === true) - (a.truth === true) || (a.truth === false) - (b.truth === false) || b.severity - a.severity);
  const cells = [1, 2, 3, 4].map((n) => (n <= d.severity ? `<i style="background:var(--s${d.severity})"></i>` : n <= d.ceiling ? `<i class="maybe"></i>` : "<i></i>")).join("");
  return `<details class="drugrow"><summary><span class="name">${esc(pretty(d.drug))}<small>${esc(pretty(d.class))}</small></span><span class="meter" aria-hidden="true">${cells}</span><span>${d.settled ? sev(d.severity) : `${d.severity ? sev(d.severity) + " " : ""}<span class="sev sevq">Open: up to ${WORDS[d.ceiling].toLowerCase()}</span>`}</span></summary>${mine.map(finding).join("") || `<p class="muted" style="padding-bottom:1rem">The knowledge base has no kidney rule for this medicine.</p>`}</details>`;
}
function riskCard(r) {
  if (!r.available) return `<section class="card"><h2>Risk estimate</h2><p style="margin-top:1rem">${rest("silent")}</p><p class="muted" style="margin-top:.6rem">${esc(r.reason)}</p></section>`;
  const top = r.contributions.filter((c) => Math.abs(c.log_odds) >= 0.02).slice(0, 7), max = Math.max(...top.map((c) => Math.abs(c.log_odds)), 0.5);
  const bar = (c) => { const w = (Math.abs(c.log_odds) / max) * (c.log_odds > 0 ? 70 : 30); return `<i style="width:${w}%;${c.log_odds > 0 ? "left:30%;background:var(--c3)" : `left:${30 - w}%;background:var(--c4)`}"></i>`; };
  return `<section class="card"><h2>Risk estimate</h2><p class="muted" style="margin:.6rem 0 1.2rem">While kidney function is uncertain, a model trained on 10,855 adults estimates the chance that eGFR is below 60. It never counts as a fact, and no verdict above uses it.</p>
    <p><span class="riskbig">${Math.round(r.probability * 100)}%</span> higher than ${r.percentile}% of adults in the survey</p>
    <div class="effects">${top.map((c) => `<div><span>${esc(c.label)}</span><span class="bar" title="${c.log_odds > 0 ? "Raises" : "Lowers"} the estimate (log-odds ${c.log_odds})">${bar(c)}</span></div>`).join("")}</div>
    <p class="small muted" style="margin-top:.8rem">Right raises the estimate, left lowers it, compared with a typical adult.${r.not_provided.length ? ` Not provided, so set to typical: ${esc(r.not_provided.join(", ").toLowerCase())}.` : ""}</p></section>`;
}
function draw(a) {
  const out = [];
  if (a.scope !== "ok") { $("#results").innerHTML = `<section class="card silent">${rest()}<h2>Adults only</h2><p class="lead">These rules come from adult dosing sections, so TACET stays silent for anyone under 18.</p></section>`; return; }
  if (!state.drugs.length) { $("#results").innerHTML = `<section class="card silent">${rest()}<h2>Nothing to check yet</h2><p class="lead">Add a medicine, or choose one of the examples above.</p></section>`; return; }
  if (a.contradictions.length) out.push(`<section class="card conflict"><h2>This record contradicts itself</h2>${a.contradictions.map((c) => `<p class="lead">${esc(c.text)}</p>`).join("")}<p class="muted" style="margin-top:.6rem">TACET does not choose a side. A verdict is given only if it holds for every plausible reading.</p></section>`);
  const [q, ...others] = a.questions;
  if (q) out.push(`<section class="card ask">${rest()}<h2>${q.reason === "conflict" ? `Check the ${esc(q.label)} again` : esc(q.question.replace("mg/dL", unit))}</h2><p>This one answer could change the verdict on ${[...new Set(q.unlocks.map((u) => pretty(u.drug)))].map((d) => `<b>${esc(d)}</b>`).join(", ")}.</p>${others.length ? `<p class="small" style="margin-top:.7rem">Then: ${others.map((o) => esc(o.label)).join(", ")}.</p>` : ""}</section>`);
  out.push(`<section class="card"><h2>Verdicts</h2><p class="muted" style="margin:.5rem 0 .8rem">Open a row to see the reasoning and the label it comes from.</p>${a.drugs.map((d) => drugRow(d, a.findings)).join("")}
    ${a.unrecognised.length ? `<p style="margin-top:1rem">${rest()} &nbsp;No knowledge of <b>${a.unrecognised.map(pretty).map(esc).join(", ")}</b>, so no rule was applied.</p>` : ""}
    ${a.assumptions.length ? `<p class="small muted" style="margin-top:1rem">Assumed: ${a.assumptions.map((x) => `${esc(x.fact)}, ${esc(x.text)}`).join("; ")}.</p>` : ""}</section>`);
  if (a.tensions.length) out.push(`<section class="card"><h2>Reasons on both sides</h2>${a.tensions.map((t) => `<div class="finding" style="margin-top:1rem"><h3>${esc(pretty(t.drug))}</h3><p>${esc(t.message)} At the same time: ${t.against.map((id) => esc(a.findings.find((f) => f.id === id).message)).join(" ")}</p></div>`).join("")}<p class="muted small">This needs a clinician’s judgement. TACET shows the tension and stops there.</p></section>`);
  out.push(`<section class="card" id="heat" hidden></section>`, riskCard(a.risk));
  const opened = new Set([...document.querySelectorAll(".drugrow[open] .name")].map((n) => n.textContent));
  $("#results").innerHTML = out.join("");
  document.querySelectorAll(".drugrow").forEach((r) => { if (opened.has($(".name", r).textContent)) r.open = true; });
}
async function heat(mine, a) {
  const f = state.facts;
  if (!f.age || !f.sex || a.scope !== "ok" || !a.drugs.length) return;
  const levels = Array.from({ length: 44 }, (_, i) => +(0.5 * 1.06 ** i).toFixed(2));
  const pts = await api("sweep", { ...payload(), creatinine: levels });
  if (mine !== ticket) return;
  const varies = a.drugs.filter((d) => new Set(pts.map((p) => p.drugs.find((x) => x.drug === d.drug).ceiling)).size > 1);
  if (!varies.length) return;
  const show = (v) => (unit === "mg/dL" ? v.toFixed(1) : Math.round(v * 88.4));
  $("#heat").hidden = false;
  $("#heat").innerHTML = `<h2>If creatinine were…</h2><p class="muted" style="margin-top:.5rem">The same rules, run for every possible result. Hover or tap for the values.</p><div class="heat">${varies.map((d) => `<div class="row"><b>${esc(pretty(d.drug))}</b><span class="cells">${pts.map((p) => { const x = p.drugs.find((y) => y.drug === d.drug); return `<i style="background:${x.settled ? `var(--s${x.severity})` : "var(--hatch)"}" title="Creatinine ${show(p.creatinine)} ${unit}, eGFR ${p.egfr}${p.crcl ? `, clearance ${p.crcl}` : ""}: ${x.settled ? WORDS[x.severity] : "still open"}"></i>`; }).join("")}</span></div>`).join("")}
    <div class="row"><span></span><span class="axis"><span>${show(levels[0])} ${unit}</span><span>${show(levels[22])}</span><span>${show(levels.at(-1))}</span></span></div></div>
    <p class="legend">${WORDS.map((w, i) => `<span><i style="background:var(--s${i});box-shadow:inset 0 0 0 1px var(--ink-3)"></i>${w}</span>`).join("")}<span><i style="background:var(--hatch)"></i>Still open</span></p>`;
}
const clean = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && v !== ""));
const payload = () => ({ facts: clean(state.facts), risk: clean(state.risk), drugs: state.drugs });
async function run() {
  const mine = ++ticket;
  try { const a = await api("assess", payload()); if (mine === ticket) { draw(a); await heat(mine, a); } }
  catch (e) { if (mine === ticket) showError($("#results"), e); }
}
function choose(id) {
  const c = cases.find((x) => x.id === id); state = structuredClone(c.record);
  document.querySelectorAll("#cases button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.id === id));
  drawForm(); run();
}
$("#record").addEventListener("input", change);
$("#record").addEventListener("submit", (e) => { e.preventDefault(); });
$("#record").addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.id === "add") { e.preventDefault(); addDrug(); } });
$("#record").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.remove) { state.drugs = state.drugs.filter((d) => d !== b.dataset.remove); drawForm(); run(); }
  if (b.id === "addbtn") addDrug();
  if (b.id === "unit") { unit = localStorage.unit = unit === "mg/dL" ? "µmol/L" : "mg/dL"; drawForm(); run(); }
});
Promise.all([api("cases"), api("kb")]).then(([c, kb]) => {
  cases = c; drugs = kb.drugs;
  $("#cases").innerHTML = c.map((x) => `<button type="button" data-id="${x.id}"><b>${esc(x.name)}</b><span>${esc(x.title)}</span></button>`).join("");
  $("#cases").onclick = (e) => { const b = e.target.closest("button"); if (b) choose(b.dataset.id); };
  choose(new URLSearchParams(location.search).get("case") || "amina");
}).catch((e) => showError($("#results"), e));
