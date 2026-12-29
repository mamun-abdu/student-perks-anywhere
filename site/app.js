const $ = (s) => document.querySelector(s);
const form = $("#filters"), list = $("#list"), empty = $("#empty"), toggle = $("#toggle");
const keys = ["q", "cat", "price", "proof", "card", "level", "sort"];
const selects = ["cat", "price", "proof", "card", "level"];
const rank = { easy: 0, medium: 1, hard: 2 };
const group = (d) => (d.sub ? d.cat + "/" + d.sub : d.cat);
const cats = [...form.elements.cat.options].map((o) => o.value);
const price = { free: 0, discount: 1 };
const items = [...list.children].map((el) => ({
  el, d: el.dataset, i: +el.dataset.i,
  name: el.querySelector("h3").textContent,
  text: (el.dataset.find + " " + [...el.querySelectorAll("h3,p,dd")].map((n) => n.textContent).join(" ")).toLowerCase(),
}));
const sorts = {
  "": (a, b) => a.i - b.i,
  az: (a, b) => a.name.replace(/^\./, "").localeCompare(b.name.replace(/^\./, "")),
  easy: (a, b) => rank[a.d.level] - rank[b.d.level] || a.i - b.i,
  cat: (a, b) => cats.indexOf(group(a.d)) - cats.indexOf(group(b.d)) ||
    price[a.d.price] - price[b.d.price] || a.name.localeCompare(b.name),
};

function read() {
  const s = {};
  for (const k of keys) {
    const f = form.elements[k];
    s[k] = f.value.trim();
  }
  return s;
}

let sorted = "";

function apply() {
  const s = read();
  const words = s.q.toLowerCase().split(/\s+/).filter(Boolean);
  let n = 0;
  if (s.sort !== sorted) {
    list.append(...[...items].sort(sorts[s.sort] || sorts[""]).map((it) => it.el));
    sorted = s.sort;
  }
  for (const it of items) {
    const d = it.d;
    const ok = (!s.cat || d.cat === s.cat || group(d) === s.cat) && (!s.price || d.price === s.price) && (!s.proof || d.proof.split(" ").includes(s.proof)) &&
      (!s.card || d.card === s.card) && (!s.level || d.level === s.level) &&
      words.every((w) => it.text.includes(w));
    it.el.hidden = !ok;
    if (ok) n++;
  }
  $("#count").textContent = n === items.length ? n + " entries" : n + " of " + items.length + " entries";
  empty.hidden = n > 0;
  empty.textContent = "No entries match. Try a shorter search or clear the filters.";
  const active = selects.filter((k) => s[k]).length;
  toggle.textContent = active ? "Filters (" + active + ")" : "Filters";
  const params = new URLSearchParams(keys.filter((k) => s[k]).map((k) => [k, s[k]])).toString();
  history.replaceState(null, "", (params ? "?" + params : location.pathname) + location.hash);
}

const params = new URLSearchParams(location.search);
for (const k of keys) {
  const v = params.get(k), f = form.elements[k];
  if (!v) continue;
  if (k === "q" || [...f.options].some((o) => o.value === v)) f.value = v;
}
form.addEventListener("input", apply);
form.elements.sort.addEventListener("change", apply);
form.addEventListener("submit", (ev) => ev.preventDefault());
form.addEventListener("reset", () => setTimeout(apply));
toggle.addEventListener("click", () => toggle.setAttribute("aria-expanded", $("#more").classList.toggle("open")));
apply();

function openHash() {
  const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  const det = el && el.querySelector("details");
  if (det) { det.open = true; el.scrollIntoView(); }
}
openHash();
addEventListener("hashchange", openHash);

$("#share").addEventListener("click", async (ev) => {
  const b = ev.currentTarget;
  try { await navigator.clipboard.writeText(location.href); b.textContent = "Copied"; }
  catch { b.textContent = "Copy from address bar"; }
  setTimeout(() => (b.textContent = "Copy link"), 1600);
});

const root = document.documentElement, theme = $("#theme");
const isDark = () => (root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";
const label = () => { theme.textContent = isDark() ? "Light" : "Dark"; theme.setAttribute("aria-label", "Switch to " + theme.textContent.toLowerCase() + " theme"); };
label();
theme.addEventListener("click", () => {
  root.dataset.theme = isDark() ? "light" : "dark";
  try { localStorage.setItem("theme", root.dataset.theme); } catch {}
  label();
});
