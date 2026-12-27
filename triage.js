import { $, api, esc, pretty, rest, showError } from "./common.js";
const MAX = 6, picks = new Set(); let people = [];
const about = (p) => [p.hypertension && "high blood pressure", p.diabetes && "diabetes", p.heart_failure && "heart failure"].filter(Boolean).join(", ") || "no condition reported";
const base = (p) => `<b>${p.age}, ${p.sex}</b><span>${p.drugs.map(pretty).map(esc).join(", ")}</span><span class="small muted">${about(p)}</span>`;
function draw() {
  $("#board").innerHTML = `<div class="people" style="margin-top:1.6rem">${people.map((p) => `<button class="person" type="button" data-id="${p.id}" aria-pressed="${picks.has(p.id)}">${base(p)}${rest("creatinine hidden")}</button>`).join("")}</div>
    <div class="bar3"><span aria-live="polite">${picks.size} of ${MAX} tests used</span><button class="btn" id="go" ${picks.size === MAX ? "" : "disabled"}>Reveal the results</button></div>`;
}
$("#board").onclick = async (e) => {
  const card = e.target.closest(".person:not(:disabled)");
  if (card) { const id = +card.dataset.id; picks.has(id) ? picks.delete(id) : picks.size < MAX && picks.add(id); draw(); $(`[data-id="${id}"]`).focus(); }
  if (e.target.id === "go") { try { reveal(await api("triage", { picks: [...picks] })); } catch (err) { showError($("#board"), err); } }
  if (e.target.id === "again") { picks.clear(); draw(); scrollTo({ top: 0 }); }
};
function reveal(r) {
  const by = Object.fromEntries(r.people.map((p) => [p.id, p]));
  const order = [...people].sort((a, b) => (by[b.id].alerts.length > 0) - (by[a.id].alerts.length > 0) || by[b.id].risk - by[a.id].risk);
  $("#board").innerHTML = `<section class="card" style="margin:1.6rem 0"><div class="outcome"><p><b>${r.you} of ${r.alerts}</b>found by you</p><p><b>${r.model} of ${r.alerts}</b>found by the model’s top six</p><p><b>${r.chance} of ${r.alerts}</b>average for random picks</p></div>
    <p class="muted" style="margin:1rem 0 1.2rem">This small board is for discussion, not proof: people with a hidden problem were deliberately over-represented (6 of 24). The full test on 2,314 people is on the Results page.</p><button class="btn" id="again">Try again</button><p class="small muted" style="margin-top:1rem">Some labels use eGFR, others creatinine clearance, which also depends on weight. The two can disagree for the same person.</p></section>
    <div class="people">${order.map((p) => { const x = by[p.id]; return `<button class="person ${x.alerts.length ? "hit" : ""}" disabled aria-pressed="${x.picked}">${base(p)}<span>eGFR <b>${x.egfr}</b>${x.clearance ? `, clearance <b>${x.clearance}</b>` : ""}</span><span class="small">${x.alerts.length ? `Now: ${x.alerts.map((a) => `${pretty(a.drug)}, ${a.verdict}`).map(esc).join("; ")}` : "No change"}</span><span class="small muted">Model: ${Math.round(x.risk * 100)}% risk${x.model_pick ? ", would test" : ""}${x.picked ? ". You tested." : ""}</span></button>`; }).join("")}</div>`;
  scrollTo({ top: 0 });
}
$("#board").innerHTML = `<p class="wait" style="margin-top:2rem">${rest()}</p>`;
api("triage").then((p) => { people = p; draw(); }).catch((e) => showError($("#board"), e));
