import { $, api, esc, rest, showError } from "./common.js";
const EXAMPLES = ["Can someone with severe kidney disease take metformin?", "What are the main causes of chronic kidney disease?", "Can potassium chloride be taken with spironolactone-type diuretics?", "How do I treat a snake bite?"];
let ticket = 0;
$("#examples").innerHTML = EXAMPLES.map((q) => `<button class="chip" type="button">${esc(q)}</button>`).join("");
$("#examples").onclick = (e) => { if (e.target.matches("button")) { $("#q").value = e.target.textContent; ask(); } };
$("#form").onsubmit = (e) => { e.preventDefault(); ask(); };
api("health").then((h) => { $("#intro").insertAdjacentText("beforeend", h.language_model ? ` Answers are written by ${h.language_model}, running on this computer.` : " No language model is running, so TACET shows the closest source sentences instead of writing an answer."); }).catch(() => {});

const cite = (p) => `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.title)}</a>, ${esc(p.section.toLowerCase())}, ${esc(p.publisher)}${p.date ? `, ${p.date.slice(0, 4)}` : ""}`;
const passages = (ps, title) => `<section class="card"><h3>${title}</h3>${ps.map((p) => `<div class="passage"><details><summary>${esc(p.title)}, ${esc(p.section.toLowerCase())} <span class="muted small">similarity ${p.similarity.toFixed(2)}</span></summary><p style="margin-top:.6rem">${esc(p.text)}</p><p class="src" style="font-family:inherit">${cite(p)}</p></details></div>`).join("")}</section>`;

function draw(a) {
  const by = Object.fromEntries(a.passages.map((p) => [p.id, p]));
  const head = a.status === "silent"
    ? `<section class="card silent">${rest("silent")}<h2>No answer</h2><p class="lead">${esc(a.reason)}</p></section>`
    : `<section class="card"><h2 style="margin-bottom:.8rem">${a.status === "answered" ? "Answer" : "Closest sentences in the library"}</h2>${a.statements.map((s) => `<div class="statement">${a.status === "answered" ? `<p>${esc(s.text)}</p>` : ""}<blockquote>${esc(s.quote)}</blockquote><p class="src" style="font-size:.88rem;font-weight:400;letter-spacing:0">${cite(by[s.source])}</p></div>`).join("")}<p class="small muted">${esc(a.mode[0].toUpperCase() + a.mode.slice(1))}. Compare each sentence with its quote: the wording can still miss a nuance.</p></section>`;
  const dropped = a.rejected.length ? `<section class="card"><h3>Removed by the checker</h3>${a.rejected.map((r) => `<p style="margin-top:.6rem"><s>${esc(r.text)}</s> <span class="muted">because ${esc(r.why)}.</span></p>`).join("")}</section>` : "";
  $("#out").innerHTML = head + dropped + passages(a.passages, a.status === "silent" ? "The closest passages, for transparency" : "Passages that were read");
}
async function ask() {
  const q = $("#q").value.trim(), mine = ++ticket;
  if (q.length < 3) return;
  $("#out").innerHTML = `<section class="card wait">${rest()}<p style="margin-top:.8rem">Searching the library…</p></section>`;
  try {
    const found = await api(`search?q=${encodeURIComponent(q)}`);
    if (mine !== ticket) return;
    $("#out").innerHTML = `<section class="card wait">${rest()}<p style="margin-top:.8rem">Found ${found.length} passages. Writing and checking the answer. This can take up to a minute on a laptop without a graphics card.</p></section>` + passages(found, "Passages found");
    const a = await api("answer", { question: q });
    if (mine === ticket) draw(a);
  } catch (e) { if (mine === ticket) showError($("#out"), e); }
}
