const $ = (s) => document.querySelector(s);
const root = document.documentElement,
  theme = $("#theme");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const isDark = () =>
  (root.dataset.theme ||
    (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";
const label = () => {
  theme.textContent = isDark() ? "Light" : "Dark";
  theme.setAttribute("aria-label", "Switch to " + theme.textContent.toLowerCase() + " theme");
};
label();
theme.addEventListener("click", () => {
  root.dataset.theme = isDark() ? "light" : "dark";
  try {
    localStorage.setItem("theme", root.dataset.theme);
  } catch {}
  label();
});

const bar = $(".searchbar");
if (bar) {
  const fit = () => root.style.setProperty("--bar-h", bar.offsetHeight + "px");
  fit();
  new ResizeObserver(fit).observe(bar);
}

const form = $("#filters");
if (form) initList();

function initList() {
  const list = $("#list"),
    empty = $("#empty"),
    toggle = $("#toggle"),
    sheet = $("#sheet"),
    scrim = $("#scrim");
  const base = new URL(document.body.dataset.root || "./", location.href);
  const keys = ["q", "cat", "price", "proof", "card", "level", "sort"];
  const selects = ["cat", "price", "proof", "card", "level"];
  const rank = { easy: 0, medium: 1, hard: 2 },
    price = { free: 0, discount: 1 };
  const group = (d) => (d.sub ? d.cat + "/" + d.sub : d.cat);
  const cats = [...form.elements.cat.options].map((o) => o.value);
  const chips = [...document.querySelectorAll(".chip")];
  const asks = [...document.querySelectorAll("[data-suggest]")];
  const askBase = asks[0].href.split("&")[0];
  const items = [...list.children].map((el) => ({
    el,
    d: el.dataset,
    i: +el.dataset.i,
    name: el.querySelector("h3").textContent,
    tags: [...el.querySelectorAll(".meta span")].map((s) => s.textContent.trim()),
    get text() {
      return (this.t ||= (
        el.dataset.find +
        " " +
        [...el.querySelectorAll("h3,p,dd")].map((n) => n.textContent).join(" ")
      ).toLowerCase());
    },
  }));
  const sorts = {
    "": (a, b) => a.i - b.i,
    az: (a, b) => a.name.replace(/^\./, "").localeCompare(b.name.replace(/^\./, "")),
    easy: (a, b) => rank[a.d.level] - rank[b.d.level] || a.i - b.i,
    cat: (a, b) =>
      cats.indexOf(group(a.d)) - cats.indexOf(group(b.d)) ||
      price[a.d.price] - price[b.d.price] ||
      a.name.localeCompare(b.name),
  };
  let sorted = "",
    shown = [],
    limit = 30;
  const wide = matchMedia("(min-width: 1024px)");
  const viewButtons = [...document.querySelectorAll(".view button")];
  const tablewrap = $("#tablewrap"),
    tbody = $("#table tbody");
  const cols = {
    name: (it) => it.name,
    cat: (it) => it.el.querySelector(".where span").textContent,
    get: (it) => it.el.querySelector(".get").textContent,
    proof: (it) => it.tags[1],
    card: (it) => it.tags[2],
    level: (it) => rank[it.d.level],
  };
  let view = "list",
    col = "",
    dir = 1;
  const start = document.body.dataset.cat,
    hero = $(".hero-copy"),
    heroHtml = hero.innerHTML,
    title = document.title;
  // Pin relative links so they survive a change of path.
  for (const a of document.querySelectorAll("a[href]"))
    if (!/^(#|https?:)/.test(a.getAttribute("href"))) a.href = a.href;
  for (const i of document.images) i.src = i.src;

  function apply(animate) {
    const s = {};
    for (const k of keys) s[k] = form.elements[k].value.trim();
    const words = s.q.toLowerCase().split(/\s+/).filter(Boolean);
    const move = animate === true && !still.matches;
    const before = new Map();
    if (move)
      for (const it of shown.slice(0, 12)) before.set(it, it.el.getBoundingClientRect().top);
    if (s.sort !== sorted) {
      list.append(...[...items].sort(sorts[s.sort] || sorts[""]).map((it) => it.el));
      sorted = s.sort;
    }
    shown = [];
    for (const it of items) {
      const d = it.d;
      const ok =
        (!s.cat || d.cat === s.cat || group(d) === s.cat) &&
        (!s.price || d.price === s.price) &&
        (!s.proof || d.proof.split(" ").includes(s.proof)) &&
        (!s.card || d.card === s.card) &&
        (!s.level || d.level === s.level) &&
        words.every((w) => it.text.includes(w));
      if (ok) shown.push(it);
      else if (!it.el.hidden) it.el.hidden = true;
    }
    if (sorted) shown.sort(sorts[sorted]);
    const table = view === "table" && wide.matches;
    if (table && col) {
      const key = cols[col];
      shown.sort((a, b) => {
        const x = key(a),
          y = key(b);
        return (typeof x === "number" ? x - y : x.localeCompare(y)) * dir || a.i - b.i;
      });
    }
    shown.forEach((it, k) => {
      const hide = !table && k >= limit;
      if (it.el.hidden !== hide) it.el.hidden = hide;
    });
    const rest = shown.length - limit;
    $("#next").hidden = table || rest <= 0;
    list.hidden = table;
    tablewrap.hidden = !table;
    if (table) drawTable();
    $("#next").textContent = "Show " + Math.min(30, rest) + " more (" + rest + " left)";
    if (move) {
      const tops = shown.slice(0, 8).map((it) => [it, it.el.getBoundingClientRect().top]);
      for (const [it, top] of tops) {
        const dy = before.has(it) ? Math.max(-80, Math.min(80, before.get(it) - top)) : 8;
        if (dy)
          it.el.animate(
            [
              { transform: "translateY(" + dy + "px)", opacity: before.has(it) ? 1 : 0 },
              { transform: "none", opacity: 1 },
            ],
            { duration: 200, easing: "ease-out" },
          );
      }
    }
    const n = shown.length;
    $("#count").textContent =
      n === items.length ? n + " entries" : n + " of " + items.length + " entries";
    $("#done").textContent = "Show " + n + (n === 1 ? " result" : " results");
    empty.hidden = n > 0;
    const active = selects.filter((k) => s[k]).length;
    toggle.textContent = active ? "Filters (" + active + ")" : "Filters";
    for (const c of chips) c.setAttribute("aria-pressed", s[c.dataset.k] === c.dataset.v);

    // A top-level category has its own page, so shared links get that page's preview.
    const page = s.cat && !s.cat.includes("/") ? s.cat : "";
    const params = new URLSearchParams(
      keys.filter((k) => s[k] && !(k === "cat" && page)).map((k) => [k, s[k]]),
    );
    if (view === "table") params.set("view", "table");
    if (view === "table" && col) {
      params.set("col", col);
      if (dir < 0) params.set("dir", "desc");
    }
    const query = params.toString();
    history.replaceState(
      null,
      "",
      base.pathname + (page ? page + "/" : "") + (query ? "?" + query : "") + location.hash,
    );

    if (start) {
      const away = s.cat !== start;
      if (away !== hero.hasAttribute("data-away")) {
        hero.toggleAttribute("data-away", away);
        if (away) hero.innerHTML = $("#home-hero").innerHTML;
        else hero.innerHTML = heroHtml;
        document.title = away ? "Student Perks Anywhere" : title;
      }
    }

    const extra = new URLSearchParams();
    if (s.q) {
      extra.set("title", "[Add] " + s.q);
      extra.set("perk", s.q);
    }
    if (s.cat)
      extra.set(
        "details",
        "Category: " +
          form.elements.cat.selectedOptions[0].text.trim().replace(/ \(\d+\)$/, "") +
          "\n\n",
      );
    for (const a of asks) a.href = askBase + (extra.size ? "&" + extra : "");
  }
  const update = () => {
    limit = 30;
    apply(true);
  };
  $("#next").addEventListener("click", () => {
    const first = shown[limit];
    limit += 30;
    apply();
    first.el.querySelector("a").focus({ preventScroll: true });
  });

  form.elements.cat.value = document.body.dataset.cat;
  const params = new URLSearchParams(location.search);
  let saved = null;
  try {
    saved = localStorage.getItem("view");
  } catch {}
  view = (params.has("view") ? params.get("view") : saved) === "table" ? "table" : "list";
  if (cols[params.get("col")]) {
    col = params.get("col");
    dir = params.get("dir") === "desc" ? -1 : 1;
  }
  function setView(v, remember) {
    view = v;
    for (const b of viewButtons) b.setAttribute("aria-pressed", b.dataset.view === v);
    if (remember)
      try {
        localStorage.setItem("view", v);
      } catch {}
  }
  setView(view);
  for (const b of viewButtons)
    b.addEventListener("click", () => {
      setView(b.dataset.view, true);
      apply();
    });
  wide.addEventListener("change", () => apply());
  const heads = [...document.querySelectorAll("#table th")];
  for (const th of heads)
    th.querySelector("button").addEventListener("click", () => {
      const c = th.dataset.col;
      dir = col === c ? -dir : 1;
      col = c;
      markSort();
      apply();
    });
  function markSort() {
    for (const o of heads)
      o.setAttribute(
        "aria-sort",
        o.dataset.col === col ? (dir > 0 ? "ascending" : "descending") : "none",
      );
  }
  markSort();

  function drawTable() {
    const frag = document.createDocumentFragment();
    for (const it of shown) {
      const tr = document.createElement("tr");
      const link = it.el.querySelector("h3 a");
      const cells = [null, cols.cat(it), cols.get(it), it.tags[1], it.tags[2], it.tags[3]];
      cells.forEach((text, k) => {
        const td = document.createElement("td");
        if (k === 0) {
          const a = document.createElement("a");
          a.href = link.href;
          a.textContent = it.name;
          td.append(a);
          if (it.d.price === "discount") {
            const s = document.createElement("span");
            s.className = "disc";
            s.textContent = "Discount";
            td.append(s);
          }
        } else {
          td.textContent = text;
          if (k === 4) td.className = { no: "ok", yes: "warn", unknown: "na" }[it.d.card];
          if (k === 5) td.className = "lvl lvl-" + it.d.level;
        }
        tr.append(td);
      });
      frag.append(tr);
    }
    tbody.replaceChildren(frag);
  }
  for (const k of keys) {
    const v = params.get(k),
      f = form.elements[k];
    if (!v) continue;
    if (k === "q" || [...f.options].some((o) => o.value === v)) f.value = v;
  }
  form.addEventListener("input", update);
  form.elements.q.addEventListener("input", update);
  form.elements.sort.addEventListener("change", update);
  form.addEventListener("submit", (ev) => ev.preventDefault());
  form.addEventListener("reset", () =>
    setTimeout(() => {
      form.elements.cat.value = "";
      update();
    }),
  );
  for (const c of chips)
    c.addEventListener("click", () => {
      const f = form.elements[c.dataset.k];
      f.value = f.value === c.dataset.v ? "" : c.dataset.v;
      update();
    });
  apply();

  const behind = [".band", ".searchbar", "#results", ".lower", "footer"].map($);
  function openSheet(open) {
    sheet.classList.toggle("open", open);
    scrim.hidden = !open;
    document.body.classList.toggle("locked", open);
    toggle.setAttribute("aria-expanded", open);
    for (const el of behind) el.inert = open;
    if (open) {
      sheet.setAttribute("role", "dialog");
      sheet.setAttribute("aria-modal", "true");
      $("#close").focus();
    } else {
      sheet.removeAttribute("role");
      sheet.removeAttribute("aria-modal");
    }
  }
  const closeSheet = () => {
    openSheet(false);
    toggle.focus();
  };
  toggle.addEventListener("click", () => openSheet(true));
  for (const el of [$("#close"), $("#done"), scrim]) el.addEventListener("click", closeSheet);
  addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && sheet.classList.contains("open")) closeSheet();
  });
  matchMedia("(min-width: 901px)").addEventListener("change", () => openSheet(false));

  function openHash() {
    const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    const det = el && el.querySelector("details");
    if (!det) return;
    const k = shown.findIndex((it) => it.el === el);
    if (k >= limit) {
      limit = k + 10;
      apply();
    }
    det.open = true;
    el.scrollIntoView();
  }
  openHash();
  addEventListener("hashchange", openHash);

  $("#share").addEventListener("click", async (ev) => {
    const b = ev.currentTarget;
    try {
      await navigator.clipboard.writeText(location.href);
      b.textContent = "Copied";
    } catch {
      b.textContent = "Copy from address bar";
    }
    setTimeout(() => (b.textContent = "Copy link"), 1600);
  });

  $("#clear").addEventListener("click", () => {
    form.reset();
    form.elements.q.focus();
  });
}
