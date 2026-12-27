// Shared helpers for every page.
export const $ = (s, el = document) => el.querySelector(s);
export const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const pretty = (d) => (d === "otc_nsaid" ? "pharmacy painkiller" : d.replaceAll("_", " "));
export const WORDS = ["No rule applies", "Monitor", "Adjust or review", "Avoid", "Contraindicated"];
export const sev = (n) => `<span class="sev sev${n}">${WORDS[n]}</span>`;
export const rest = (label = "") => `<span class="rest" ${label ? `role="img" aria-label="${esc(label)}"` : 'aria-hidden="true"'}></span>`;

export async function api(path, body) {
  let res;
  try {
    res = await fetch(`/api/${path}`, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined);
  } catch {
    throw new Error("The TACET server is not answering. Check that the start window is still open.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "One of the values is outside the allowed range. Check the highlighted fields.");
  return data;
}
export const showError = (el, e) => { el.innerHTML = `<p class="error" role="alert">${esc(e.message)}</p>`; };

const pages = [["consult.html", "Consultation"], ["triage.html", "Triage"], ["library.html", "Library"], ["results.html", "Results"]];
const here = location.pathname.split("/").pop();
document.body.insertAdjacentHTML("afterbegin", `<a class="skip" href="#main">Skip to content</a>
  <header class="top wrap"><a class="brand" href="index.html">${rest()}TACET</a>
  <nav class="main" aria-label="Main">${pages.map(([u, t]) => `<a href="${u}" ${u === here ? 'aria-current="page"' : ""}>${t}</a>`).join("")}</nav></header>`);
document.body.insertAdjacentHTML("beforeend", `<footer class="wrap"><p>TACET is a student project for learning. It is not a medical device, has not been clinically validated, and must not guide treatment. “No rule applies” does not mean “safe”.</p>
  <p>Data: NHANES (CDC), openFDA drug labels, NIDDK. Demo patients are fictional; the Triage page uses de-identified public survey records.</p></footer>`);
