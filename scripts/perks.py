#!/usr/bin/env python3
"""Build the README and website from data/perks.json and check its links.

  python3 scripts/perks.py build          rewrite the generated parts of README.md
  python3 scripts/perks.py build --check  fail if README.md is out of date
  python3 scripts/perks.py site           write the website to _site/
  python3 scripts/perks.py links          check every URL
"""
import html
import json
import shutil
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from string import Template
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "perks.json"
README = ROOT / "README.md"
SITE = ROOT / "site"
OUT = ROOT / "_site"
REPO = "https://github.com/mamun-abdu/student-perks-anywhere"
HOME = "https://mamun-abdu.github.io/student-perks-anywhere/"
FIELDS = ["id", "section", "name", "url", "get", "who", "proof", "proof_types",
          "card", "card_required", "difficulty", "price", "value", "claim", "notes", "status"]
UNSTATED = "Not stated"


def load():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    sections = {s["id"]: s for s in data["sections"]}
    seen, errors = set(), []
    for p in data["perks"]:
        pid = p.get("id", "?")
        errors += [f"{pid}: missing {f}" for f in FIELDS if not p.get(f)]
        if pid in seen:
            errors.append(f"{pid}: duplicate id")
        seen.add(pid)
        checks = [("section", sections), ("status", data["statuses"]),
                  ("card_required", data["card_options"]), ("difficulty", data["difficulties"]), ("price", data["prices"])]
        errors += [f"{pid}: unknown {f}" for f, allowed in checks if p.get(f) not in allowed]
        subs = {x["id"] for x in sections.get(p.get("section"), {}).get("subsections", [])}
        if p.get("sub") not in (subs or {None}):
            errors.append(f"{pid}: unknown or missing sub")
        if any(t not in data["proof_types"] for t in p.get("proof_types", [])):
            errors.append(f"{pid}: unknown proof type")
        if not p.get("url", "").startswith("https://"):
            errors.append(f"{pid}: url must be https")
    if errors:
        sys.exit("\n".join(errors))
    order = {}
    for s in data["sections"]:
        for sub in [x["id"] for x in s.get("subsections", [])] or [None]:
            order[(s["id"], sub)] = len(order)
    data["perks"].sort(key=lambda p: (order[(p["section"], p.get("sub"))],
                                      p["price"] != "free", alpha(p["name"])))
    data["left_out"].sort(key=lambda x: alpha(x["name"]))
    return data


def alpha(name):
    return name.lower().lstrip(".")


def slug(title):
    return "".join(c for c in title.lower().replace(" ", "-") if c.isalnum() or c == "-")


def md(text):
    # GitHub reads text between two dollar signs as math.
    return text.replace("$", "\\$")


def sentence(text):
    text = md(text)
    return text if text.endswith((".", "!", "?")) else text + "."


def badge(label, value, color, href):
    q = lambda s: quote(s.replace("-", "--").replace("_", "__"))
    img = f"https://img.shields.io/badge/{q(label)}-{q(value)}-{color}?style=flat-square"
    return f"[![{label}: {value}]({img})]({href})"


def summary(data):
    n = len(data["perks"])
    badges = " ".join([badge("entries", str(n), "b3361b", "#contents"),
                       badge("last checked", data["checked"], "625d55", f"{REPO}/commits/main/data/perks.json"),
                       badge("license", "CC0-1.0", "625d55", "LICENSE")])
    return f"{badges}\n\n**[Search and filter all {n} entries on the website]({HOME})**"


def proof_label(data, p):
    if p["proof_types"] == ["unknown"]:
        return "Proof not stated"
    return " or ".join(data["proof_types"][t] for t in p["proof_types"])


def card_label(data, p):
    if p["card_required"] == "unknown":
        return "Card not stated"
    return data["card_options"][p["card_required"]]


def entry_md(data, p):
    tags = [data["prices"][p["price"]], proof_label(data, p), card_label(data, p),
            data["difficulties"][p["difficulty"]]]
    if p["value"] != UNSTATED:
        tags.append(f"Value: {md(p['value'])}")
    facts = [("Who", p["who"]), ("Proof", p["proof"]), ("How to claim", p["claim"])]
    if p["card"] not in (UNSTATED, "No", "Not needed"):
        facts.append(("Card", p["card"]))
    facts.append(("Note", p["notes"]))
    body = "<br>".join(f"<b>{k}:</b> {sentence(v)}" for k, v in facts)
    if len(data["statuses"]) > 1:
        body += f" {data['statuses'][p['status']]}."
    if p.get("sources"):
        body += " Sources: " + ", ".join(f'<a href="{html.escape(u)}">{i}</a>'
                                         for i, u in enumerate(p["sources"], 1)) + "."
    return (f'- [{p["name"]}]({p["url"]}) - {sentence(p["get"])} '
            f'<details><summary><i>{" · ".join(tags)}</i></summary>{body}</details>')


def groups(data, s):
    items = [p for p in data["perks"] if p["section"] == s["id"]]
    if not s.get("subsections"):
        return [(None, items)]
    return [(x, [p for p in items if p["sub"] == x["id"]]) for x in s["subsections"]]


def render(data):
    perks = data["perks"]
    out = ["## Contents", "", "- [Start here](#start-here)"]
    for s in data["sections"]:
        out.append(f"- [{s['title']}](#{slug(s['title'])})")
        out += [f"  - [{x['title']}](#{slug(x['title'])})" for x in s.get("subsections", [])]
    out += ["- [Left out, and why](#left-out-and-why)",
            "- [Getting verified without a .edu email](#getting-verified-without-a-edu-email)",
            "- [More lists](#more-lists)", "", "## Start here", "",
            "Ten picks that suit most students. Each links to its details on the website.", ""]
    for p in sorted((p for p in perks if "top" in p), key=lambda p: p["top"]):
        out.append(f"- [{p['name']}]({HOME}#{p['id']}) - {md(p['top_reason'])}")
    out.append("")

    for s in data["sections"]:
        n = sum(p["section"] == s["id"] for p in perks)
        out += [f"## {s['title']}", "", f"{n} entries. [Filter these on the website]({HOME}?cat={s['id']}).", ""]
        for sub, items in groups(data, s):
            if sub:
                out += [f"### {sub['title']}", ""]
            out += [entry_md(data, p) for p in items] + [""]
    out += ["## Left out, and why", "",
            f"Offers that other lists recommend but that have ended, are limited to a few countries, "
            f"need a .edu email, or can't be claimed by individual students. Checked in {data['checked']}.", ""]
    out += [f"- [{x['name']}]({x['url']}) - {md(x['why'])}" for x in data["left_out"]]
    return "\n".join(out)


def fill(text, name, body):
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    head, rest = text.split(start)
    return f"{head}{start}\n\n{body}\n\n{end}{rest.split(end)[1]}"


def build(check):
    data = load()
    text = README.read_text(encoding="utf-8")
    new = fill(fill(text, "summary", summary(data)), "perks", render(data))
    if check:
        if new != text:
            sys.exit("README.md is out of date. Run: python3 scripts/perks.py build")
        print("README.md is up to date")
    else:
        README.write_text(new, encoding="utf-8")


e = html.escape


def options(pairs, values):
    values = list(values)
    return "".join(f'<option value="{k}">{e(v)} ({values.count(k)})</option>' for k, v in pairs)


def entry(data, p, i, titles):
    status = e(data["statuses"][p["status"]])
    proof, card = proof_label(data, p), card_label(data, p)
    sub = p.get("sub", "")
    where = titles[sub or p["section"]]
    pick = '<span class="pick">Top pick</span>' if "top" in p else ""
    facts = [("How to claim", p["claim"]), ("Who", p["who"]), ("Proof", p["proof"]),
             ("Card", p["card"]), ("Note", p["notes"])]
    dl = "".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in facts)
    src = "".join(f'<a href="{e(u)}">Source {n}</a>' for n, u in enumerate(p.get("sources", []), 2))
    report = f"{REPO}/issues/new?template=report.yml&amp;perk={quote(p['name'])}"
    value = f'<span class="value">{e(p["value"])}</span>' if p["value"] != UNSTATED else ""
    return (
        f'<li class="entry" id="{p["id"]}" data-i="{i}" data-cat="{p["section"]}" data-sub="{sub}" data-price="{p["price"]}" '
        f'data-find="{e(titles[p["section"]])}" '
        f'data-proof="{" ".join(p["proof_types"])}" data-card="{p["card_required"]}" '
        f'data-level="{p["difficulty"]}">'
        f'<div class="head"><h3><a href="{e(p["url"])}">{e(p["name"])}</a></h3>{pick}{value}</div>'
        f'<p class="get">{e(p["get"])}</p>'
        f'<p class="meta"><span>{e(where)}</span><span>{data["prices"][p["price"]]}</span><span>{e(proof)}</span>'
        f'<span>{card}</span><span class="lvl lvl-{p["difficulty"]}">{data["difficulties"][p["difficulty"]]}</span></p>'
        f'<details><summary>How to claim<span class="sr"> {e(p["name"])}</span></summary>'
        f'<dl>{dl}</dl><p class="foot"><span>{status}</span>{src}'
        f'<a href="{report}">Report what happened</a></p></details></li>'
    )


def categories(data):
    out = []
    for s in data["sections"]:
        items = [p for p in data["perks"] if p["section"] == s["id"]]
        out.append(f'<option value="{s["id"]}">{e(s["title"])} ({len(items)})</option>')
        for x in s.get("subsections", []):
            n = sum(p["sub"] == x["id"] for p in items)
            out.append(f'<option value="{s["id"]}/{x["id"]}">&nbsp;&nbsp;&nbsp;{e(x["title"])} ({n})</option>')
    return "".join(out)


def site():
    data = load()
    perks = data["perks"]
    titles = {s["id"]: s["title"] for s in data["sections"]}
    titles |= {x["id"]: x["title"] for s in data["sections"] for x in s.get("subsections", [])}
    ordered = sorted(perks, key=lambda p: p.get("top", 99))
    page = Template((SITE / "index.html").read_text(encoding="utf-8")).substitute(
        home=HOME, repo=REPO, total=len(perks), checked=e(data["checked"]),
        nocard=sum(p["card_required"] == "no" for p in perks),
        noproof=sum("none" in p["proof_types"] for p in perks),
        cats=categories(data),
        prices=options(data["prices"].items(), (p["price"] for p in perks)),
        proofs=options(data["proof_types"].items(), (t for p in perks for t in p["proof_types"])),
        cards=options(data["card_options"].items(), (p["card_required"] for p in perks)),
        levels=options(data["difficulties"].items(), (p["difficulty"] for p in perks)),
        entries="\n".join(entry(data, p, i, titles) for i, p in enumerate(ordered)),
        left="\n".join(f'<li><a href="{e(x["url"])}">{e(x["name"])}</a><span>{e(x["why"])}</span></li>'
                       for x in data["left_out"]),
        leftcount=len(data["left_out"]),
    )
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(SITE, OUT)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    shutil.copy(DATA, OUT / "perks.json")
    shutil.copy(ROOT / "docs" / "social-preview.png", OUT / "social-preview.png")
    print(f"Wrote {len(perks)} entries to _site/")


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36",
        "Accept": "text/html,*/*",
    })
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return url, r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:
            code = type(e).__name__
    return url, code


def links():
    data = load()
    urls = {p["url"] for p in data["perks"]} | {x["url"] for x in data["left_out"]}
    urls |= {u for p in data["perks"] for u in p.get("sources", [])}
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(fetch, sorted(urls)))
    dead = [(u, c) for u, c in results if c in (404, 410)]
    # Many sites refuse scripted requests, so anything else is only a warning.
    unsure = [(u, c) for u, c in results if c != 200 and (u, c) not in dead]
    for u, c in unsure:
        print(f"warning {c}  {u}")
    for u, c in dead:
        print(f"DEAD    {c}  {u}")
    print(f"{len(urls)} links: {len(urls) - len(dead) - len(unsure)} ok, {len(unsure)} unclear, {len(dead)} dead")
    if dead:
        sys.exit(1)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["build"]:
        build("--check" in args)
    elif args == ["site"]:
        site()
    elif args == ["links"]:
        links()
    else:
        sys.exit(__doc__)
