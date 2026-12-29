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
          "card", "card_required", "difficulty", "value", "claim", "notes", "status"]
UNSTATED = "Not stated"


def load():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    sections = {s["id"] for s in data["sections"]}
    seen, errors = set(), []
    for p in data["perks"]:
        pid = p.get("id", "?")
        errors += [f"{pid}: missing {f}" for f in FIELDS if not p.get(f)]
        if pid in seen:
            errors.append(f"{pid}: duplicate id")
        seen.add(pid)
        checks = [("section", sections), ("status", data["statuses"]),
                  ("card_required", data["card_options"]), ("difficulty", data["difficulties"])]
        errors += [f"{pid}: unknown {f}" for f, allowed in checks if p.get(f) not in allowed]
        if any(t not in data["proof_types"] for t in p.get("proof_types", [])):
            errors.append(f"{pid}: unknown proof type")
        if not p.get("url", "").startswith("https://"):
            errors.append(f"{pid}: url must be https")
    if errors:
        sys.exit("\n".join(errors))
    return data


def slug(title):
    return "".join(c for c in title.lower().replace(" ", "-") if c.isalnum() or c == "-")


def md(text):
    # GitHub reads text between two dollar signs as math.
    return text.replace("$", "\\$")


def sentence(text):
    text = md(text)
    return text if text.endswith((".", "!", "?")) else text + "."


def summary(data):
    return (f"**[Search and filter all {len(data['perks'])} entries on the website]"
            f"({HOME})** · Last checked {data['checked']}")


def entry_md(data, p):
    proof = " or ".join(data["proof_types"][t] for t in p["proof_types"])
    tags = ["Proof not stated" if p["proof_types"] == ["unknown"] else proof]
    if p["card"] != UNSTATED and p["card_required"] != "unknown":
        tags.append(data["card_options"][p["card_required"]])
    tags.append(data["difficulties"][p["difficulty"]])
    if p["value"] != UNSTATED:
        tags.append(f"Stated value: {md(p['value'])}")
    claim = f"**How to claim:** {sentence(p['claim'])}"
    if p["card"] not in (UNSTATED, "No", "No (free)", "Not needed"):
        claim += f" **Card:** {sentence(p['card'])}"
    note = f"**Note:** {sentence(p['notes'])}"
    if len(data["statuses"]) > 1:
        note += f" {data['statuses'][p['status']]}."
    if p.get("sources"):
        note += " Sources: " + ", ".join(f"[{i}]({u})" for i, u in enumerate(p["sources"], 1)) + "."
    return [f'- <a id="{p["id"]}"></a>[{p["name"]}]({p["url"]}) - {sentence(p["get"])}<br>*{" · ".join(tags)}*',
            f"  - **Who:** {sentence(p['who'])} **Proof:** {sentence(p['proof'])}",
            f"  - {claim}",
            f"  - {note}"]


def render(data):
    perks = data["perks"]
    out = ["## Contents", "", "- [Start here](#start-here)"]
    for s in data["sections"]:
        n = sum(p["section"] == s["id"] for p in perks)
        out.append(f"- [{s['title']}](#{slug(s['title'])}) ({n})")
    out += [f"- [Left out, and why](#left-out-and-why) ({len(data['left_out'])})",
            "- [Getting verified without a .edu email](#getting-verified-without-a-edu-email)",
            "- [More lists](#more-lists)", "", "## Start here", ""]
    for i, p in enumerate(sorted((p for p in perks if "top" in p), key=lambda p: p["top"]), 1):
        out.append(f"{i}. [{p['name']}](#{p['id']}) - {md(p['top_reason'])}")
    out.append("")

    back = ["", "[Back to contents](#contents)", ""]
    for s in data["sections"]:
        out += [f"## {s['title']}", ""]
        for p in perks:
            if p["section"] == s["id"]:
                out += entry_md(data, p)
        out += back

    out += ["## Left out, and why", "",
            f"Offers that other lists recommend but that are closed, limited to a few countries, or need a .edu email. Checked in {data['checked']}.", ""]
    out += [f"- [{x['name']}]({x['url']}) - {md(x['why'])}" for x in data["left_out"]]
    return "\n".join(out + back[:2])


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
    proof = " or ".join(data["proof_types"][t] for t in p["proof_types"])
    if p["proof_types"] == ["unknown"]:
        proof = "Proof not stated"
    card = {"no": "No card", "yes": "Card needed", "unknown": "Card not stated"}[p["card_required"]]
    facts = [("How to claim", p["claim"]), ("Who", p["who"]), ("Proof", p["proof"]),
             ("Card", p["card"]), ("Note", p["notes"])]
    dl = "".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in facts)
    src = "".join(f'<a href="{e(u)}">Source {n}</a>' for n, u in enumerate(p.get("sources", []), 2))
    report = f"{REPO}/issues/new?template=report.yml&amp;perk={quote(p['name'])}"
    value = f'<span class="value">{e(p["value"])}</span>' if p["value"] != UNSTATED else ""
    return (
        f'<li class="entry" id="{p["id"]}" data-i="{i}" data-cat="{p["section"]}" '
        f'data-proof="{" ".join(p["proof_types"])}" data-card="{p["card_required"]}" '
        f'data-level="{p["difficulty"]}">'
        f'<div class="head"><h3><a href="{e(p["url"])}">{e(p["name"])}</a></h3>{value}</div>'
        f'<p class="get">{e(p["get"])}</p>'
        f'<p class="meta"><span>{e(titles[p["section"]])}</span><span>{e(proof)}</span>'
        f'<span>{card}</span><span class="lvl lvl-{p["difficulty"]}">{data["difficulties"][p["difficulty"]]}</span></p>'
        f'<details><summary>How to claim<span class="sr"> {e(p["name"])}</span></summary>'
        f'<dl>{dl}</dl><p class="foot"><span>{status}</span>{src}'
        f'<a href="{report}">Report what happened</a></p></details></li>'
    )


def site():
    data = load()
    perks = data["perks"]
    titles = {s["id"]: s["title"] for s in data["sections"]}
    ordered = sorted(perks, key=lambda p: p.get("top", 99))
    page = Template((SITE / "index.html").read_text(encoding="utf-8")).substitute(
        home=HOME, repo=REPO, total=len(perks), checked=e(data["checked"]),
        nocard=sum(p["card_required"] == "no" for p in perks),
        noproof=sum("none" in p["proof_types"] for p in perks),
        cats=options(titles.items(), (p["section"] for p in perks)),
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
