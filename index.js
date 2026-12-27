import { $, api, esc, sev, pretty, rest, WORDS } from "./common.js";
const slider = $("#cr"), levels = Array.from({ length: 40 }, (_, i) => +(0.6 * 1.055 ** i).toFixed(2));
const record = { facts: { age: 71, sex: "female", weight: 68, otc_nsaid: "no" }, drugs: ["metformin", "lisinopril", "gabapentin"] };
let points = [], unknown;

function draw() {
  const i = +slider.value, at = i ? points[i - 1] : unknown;
  if (!at) return;
  $("#value").innerHTML = i ? `${at.creatinine.toFixed(1)} mg/dL.` : `${rest("not measured")}`;
  slider.setAttribute("aria-valuetext", i ? `Creatinine ${at.creatinine} milligrams per decilitre, eGFR ${at.egfr}` : "Not measured");
  for (const d of at.drugs) {
    const el = $(`[data-drug=${d.drug}]`), open = !d.settled;
    el.style.background = open ? "var(--hatch)" : d.severity ? `var(--s${d.severity})` : "transparent";
    el.style.color = d.severity > 2 && !open ? "#fff" : "";
  }
  $("#verdicts").innerHTML = at.drugs.map((d) => `<li><b>${pretty(d.drug)}</b>${d.settled ? sev(d.severity) : `<span class="sev sevq">Open: up to ${WORDS[d.ceiling].toLowerCase()}</span>`}</li>`).join("")
    + `<li class="muted"><span>eGFR (kidney function)</span><b>${i ? at.egfr : "unknown"}</b></li>`;
}
(async () => {
  try {
    [points, unknown] = await Promise.all([api("sweep", { ...record, creatinine: levels }), api("assess", record)]);
    const worst = points.map((p) => Math.max(...p.drugs.map((d) => d.severity)));
    $("#strip").innerHTML = `<i class="q"></i>` + worst.map((w) => `<i style="background:var(--s${w})"></i>`).join("");
    slider.oninput = draw; draw();
    // One demonstration pass, dropped as soon as the visitor touches the slider.
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      let stop = false; const path = [...Array(41).keys(), ...Array(41).keys().toArray().reverse()];
      slider.addEventListener("pointerdown", () => (stop = true)); slider.addEventListener("keydown", () => (stop = true));
      await new Promise((r) => setTimeout(r, 900));
      for (const v of path) { if (stop) break; slider.value = v; draw(); await new Promise((r) => setTimeout(r, v === 40 ? 700 : 45)); }
    }
  } catch (e) { $("#verdicts").innerHTML = `<li>${esc(e.message)}</li>`; }
})();
api("reports").then(({ integration_experiment: x, ml_metrics: m }) => {
  const ml = x.strategies["ML only: highest risk"], t = m.test["2017-2020"].models, pct = (v) => Math.round(v * 100) + "%";
  $("#figures").innerHTML = [
    [pct(x.awareness.never_told_survey_weighted), `of adults with a low eGFR who take a medicine TACET knows had never been told their kidneys were weak (${x.awareness.low_egfr_on_known_drug} people, one blood test each).`],
    [pct(x.verdict_already_settled / x.people_on_a_known_drug), `of people on these medicines need no kidney test to settle their verdicts. The rules can prove it.`],
    [`${pct(ml.share_of_people)}`, `of the remaining people must be tested, riskiest first, to find 80% of the hidden problems. At random it takes ${pct(x.random_tests_for_80pct / x.open_without_creatinine)}. Oldest first is almost as good: ${pct(x.strategies["Age, oldest first"].share_of_people)}.`],
  ].map(([b, s]) => `<p><b>${b}</b><span class="muted">${s}</span></p>`).join("");
}).catch(() => {});
