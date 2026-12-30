#!/usr/bin/env python3
"""Render the banner, link previews and share images.

Requires Chrome or Chromium (or CHROME set to its path), Node.js 22+ and Pillow.
The images don't depend on data/perks.json, so adding or removing offers
doesn't require rendering them again.
"""

import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DOCS = ROOT / "docs"
TAGLINE = "Free tools, software and courses for students, with clear eligibility rules."
URL = "mamun-abdu.github.io/student-perks-anywhere"

CATEGORIES = {
    "dev": (
        "Developer and cloud",
        "Free tools and software for coding, hosting and launching projects.",
    ),
    "ai": (
        "AI, data and machine learning",
        "Free tools, software and courses for data analysis and AI.",
    ),
    "security": (
        "Security",
        "Free tools, software and courses for securing accounts, code and systems.",
    ),
    "design": (
        "Design, video and audio",
        "Free tools and software for design, video editing and audio production.",
    ),
    "eng": (
        "Engineering, CAD and games",
        "Free tools and software for engineering, architecture and game development.",
    ),
    "work": (
        "Research and productivity",
        "Free tools and software for research, writing and organizing your studies.",
    ),
    "learn": (
        "Courses and certificates",
        "Free courses for students learning a new subject or preparing for a certificate.",
    ),
    "lang": (
        "Languages and study",
        "Free tools and courses for learning languages, taking notes and reviewing what you study.",
    ),
    "programs": (
        "Programs, hackathons and fellowships",
        "Internships, fellowships, hackathons and scholarships for students.",
    ),
    "news": (
        "News and streaming",
        "Student discounts on news, music and video streaming.",
    ),
    "myths": (
        "Student offers that don't work the way people say",
        "Popular claims about student perks, compared with the providers' eligibility rules.",
    ),
}

CSS = """
@font-face{font-family:D;src:url(FONTS/display.woff2)}
@font-face{font-family:B;src:url(FONTS/body.woff2);font-weight:400}
@font-face{font-family:B;src:url(FONTS/body-bold.woff2);font-weight:600}
@font-face{font-family:M;src:url(FONTS/mono.woff2)}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100%;height:100%;overflow:hidden}
body{background:#0f3328;color:#f3f4ef;font-family:B,sans-serif;position:relative;
-webkit-font-smoothing:antialiased}
h1{font-family:D,sans-serif;font-weight:400;letter-spacing:-.03em;line-height:.98;text-wrap:balance}
p{color:#c5d6cc;text-wrap:pretty}
.brand{display:flex;align-items:center;gap:14px;font:32px/1 D,sans-serif;letter-spacing:-.015em}
.brand svg{width:48px;height:48px;flex:none}
.globe{position:absolute;z-index:0}
.globe svg{width:100%;height:100%;display:block}
.page{position:absolute;inset:0;z-index:1;display:flex;flex-direction:column}
.label{font-family:M,monospace;color:#f2b33d}

.banner .page{padding:0 64px;justify-content:center}
.banner .globe{width:370px;height:370px;right:28px;top:15px}
.banner h1{font-size:69px;white-space:nowrap;margin:0 0 24px}
.banner p{font-size:33px;line-height:1.3;max-width:790px}
.banner .banner-foot{margin-top:28px;gap:14px}
.banner .banner-foot svg{width:40px;height:40px}
h1 span{color:#f2b33d}
.banner .label{font-size:25px;margin-top:26px}

.land .page{padding:52px 64px 48px}
.land .globe{width:440px;height:440px;right:-72px;top:100px}
.land .copy{margin:auto 0;width:780px}
.land h1{font-size:108px;margin-bottom:28px}
.land .copy p{font-size:35px;line-height:1.25;width:760px}
.land .label{font-size:24px;line-height:1.3}
.land .brand .label{font-size:24px}
.land.main .copy p{font-size:34px}
.land.cat h1{font-size:76px;line-height:1.02;margin-bottom:24px;width:740px}
.land.cat .copy p{font-size:31px;width:730px}
.land.cat.long h1{font-size:66px}
.land.myth h1{font-size:66px}

.portrait .page{padding:64px 64px 58px}
.portrait .brand{font-size:38px;gap:18px}
.portrait .brand svg{width:58px;height:58px}
.portrait h1{font-size:104px;line-height:1;margin-top:64px}
.portrait.long h1{font-size:86px;line-height:1.02}
.portrait .desc{font-size:37px;line-height:1.3;margin-top:28px}
.portrait .art{display:flex;align-items:center;justify-content:center;flex:1;min-height:0;padding:28px 0}
.portrait .art svg{width:100%;height:100%;display:block}
.portrait .details{background:#f3f4ef;color:#14211b;border-radius:26px;padding:10px 38px}
.portrait .details div{display:flex;align-items:center;gap:22px;padding:25px 0;
border-bottom:2px solid #d5dbd3;font:46px/1.1 D,sans-serif;letter-spacing:-.015em}
.portrait .details div:last-child{border:0}
.check{width:42px;height:42px;border-radius:50%;background:#0e5c42;display:flex;
align-items:center;justify-content:center;flex:none}
.check svg{width:24px;height:24px}
.portrait .foot{margin-top:40px}
.portrait .foot .label{font-size:26px;margin-bottom:12px}
.portrait .url{color:#f3f4ef;font:600 39px/1.2 B,sans-serif;white-space:nowrap}
"""


def assets():
    icon = (SITE / "favicon.svg").read_text(encoding="utf-8").strip()
    globe = (SITE / "globe.svg").read_text(encoding="utf-8").strip()
    return icon, globe


def document(css_class, body):
    css = CSS.replace("FONTS", (SITE / "fonts").as_uri())
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><style>{css}</style><body class="{css_class}">{body}</body></html>'


def jobs():
    icon, globe = assets()
    brand = f'<div class="brand">{icon}Student Perks Anywhere</div>'
    e = html.escape
    out = []

    banner = (
        f'<div class="globe">{globe}</div><div class="page">'
        "<h1>Student Perks <span>Anywhere</span></h1>"
        "<p>Free tools, software and courses for students</p>"
        f'<div class="brand banner-foot">{icon}<span class="label">Check eligibility before you apply</span></div>'
        "</div>"
    )
    out.append(("banner.png", 1280, 400, 2, document("banner", banner)))

    def landscape(title, desc, label, kind=""):
        return document(
            "land " + kind,
            f'<div class="globe">{globe}</div><div class="page">{brand}'
            f'<div class="copy"><h1>{title}</h1><p>{desc}</p></div>'
            f'<div class="label">{label}</div></div>',
        )

    out.append(
        (
            "social-preview.png",
            1280,
            640,
            1,
            document(
                "land main",
                f'<div class="globe">{globe}</div><div class="page">'
                f'<div class="brand">{icon}<span class="label">Eligibility · Proof · Payment cards</span></div>'
                '<div class="copy"><h1>Student Perks<br><span>Anywhere</span></h1>'
                "<p>Free tools, software and courses for students,<br>with clear eligibility rules.</p></div>"
                f'<div class="label">{URL}</div></div>',
            ),
        )
    )

    check = (
        '<span class="check"><svg viewBox="0 0 24 24" fill="none" stroke="#f3f4ef" '
        'stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m5 12 4.5 4.5L19 7"/></svg></span>'
    )
    for key, (title, desc) in CATEGORIES.items():
        long = " long" if len(title) > 24 else ""
        myth = key == "myths"
        label = "Official sources for every claim" if myth else "Check eligibility before you apply"
        out.append(
            (
                f"share/og/{key}.png",
                1200,
                630,
                1,
                landscape(
                    e(title).replace("News and streaming", "News and<br>streaming"),
                    e(desc),
                    label,
                    "cat" + long + (" myth" if myth else ""),
                ),
            )
        )
        rows = (
            ["The claim", "What the provider actually says", "A link to the official source"]
            if myth
            else ["Who is eligible", "What proof you need", "Whether you need a card"]
        )
        details = "".join(f"<div>{check}{e(row)}</div>" for row in rows)
        portrait = document(
            "portrait" + long,
            f'<div class="page">{brand}<h1>{e(title)}</h1><p class="desc">{e(desc)}</p>'
            f'<div class="art">{globe}</div>'
            f'<div class="details">{details}</div>'
            f'<div class="foot"><div class="label">Check eligibility before you apply</div>'
            f'<div class="url">{URL}</div></div></div>',
        )
        out.append((f"share/{key}.png", 1080, 1350, 1, portrait))
    out.append(("screenshot-desktop.png", 1440, 1000, 1, preview()))
    out.append(("screenshot-mobile.png", 390, 844, 2, preview()))
    return out


def preview():
    """An illustration of the website with no offers, dates or counts."""
    icon, globe = assets()
    css = (SITE / "style.css").read_text(encoding="utf-8")
    css = css.replace("url(fonts/", "url(" + (SITE / "fonts").as_uri() + "/")
    fields = "".join(
        f'<label class="field"><span>{label}</span><select><option>{value}</option></select></label>'
        for label, value in [
            ("Category", "Any category"),
            ("Price", "Any"),
            ("Proof needed", "Any"),
            ("Payment card", "Any"),
            ("Difficulty", "Any"),
        ]
    )
    cards = [
        (
            "Before you apply",
            "Check who is eligible",
            "See which countries, schools and students qualify, and what proof you need.",
            [("School email", ""), ("ID check", ""), ("No card", "ok")],
        ),
        (
            "When you're ready",
            "Follow the steps to claim it",
            "Find out whether you need a payment card, then open the provider's official page.",
            [("Free", "ok"), ("Discount", ""), ("Official source", "")],
        ),
        (
            "Your search",
            "Share the filters you used",
            "Copy a link to send another student the same search results.",
            [("List", ""), ("Table", "")],
        ),
    ]
    entries = "".join(
        '<li class="entry" style="padding-bottom:18px">'
        f'<p class="where"><span>{k}</span></p><div class="head"><h3>{t}</h3></div>'
        f'<p class="get">{d}</p><p class="meta">'
        + "".join(f'<span class="{c}">{e}</span>' for e, c in tags)
        + "</p></li>"
        for k, t, d, tags in cards
    )
    return f"""<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>{css}
html,body{{overflow:hidden}}
.preview-globe svg{{display:block;width:100%;height:100%}}
.preview-features{{display:flex;gap:28px;margin-top:28px;color:var(--band-fg);font-weight:600}}
.preview-features span{{border-left:2px solid #3f6656;padding-left:14px}}
@media(max-width:640px){{
.preview-features{{flex-direction:column;gap:12px;margin:18px 0 0;font-size:16px}}
}}
</style></head><body>
<div class="band"><header class="bar wrap">
<a class="brand" href="#">{icon.replace("<svg ", '<svg width="26" height="26" ')}Student Perks Anywhere</a>
<nav><a class="wide" href="#">Offers that don't hold up</a><a class="wide" href="#">GitHub</a>
<span class="btn-s">Suggest<span class="wide-i"> an offer</span></span></nav></header>
<section class="hero wrap"><div class="hero-copy">
<p class="kicker">Checked against official terms</p>
<h1>Student perks that work outside the US</h1>
<p class="lede">{TAGLINE}</p>
<div class="preview-features"><span>Who qualifies</span><span>Proof needed</span><span>Payment cards</span></div>
</div><figure class="globe preview-globe">{globe}</figure></section></div>
<main><div class="searchbar"><div class="wrap row">
<label class="search"><span class="sr">Search</span><input type="search" placeholder="Search student perks"></label>
<button type="button" id="toggle">Filters</button></div>
<div class="wrap chips"><button class="chip">No card needed</button><button class="chip">No proof needed</button>
<button class="chip">Free</button><button class="chip">Easy to claim</button></div></div>
<div class="wrap layout"><form id="filters"><div id="sheet"><div class="sheet-head"><h2>Filters</h2></div>
<div class="fields">{fields}</div></div></form>
<section><div class="toolbar"><h2 id="count">Find your perks</h2><div class="tools">
<div class="view"><button aria-pressed="true">List</button><button aria-pressed="false">Table</button></div>
<button>Copy link</button></div></div><ol id="list">{entries}</ol></section></div></main>
</body></html>"""


def chrome():
    candidates = [
        os.environ.get("CHROME"),
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if c and shutil.which(c):
            return shutil.which(c)
    sys.exit("Chrome or Chromium not found. Set CHROME to the browser executable.")


def main():
    browser = chrome()
    node = shutil.which("node")
    if not node:
        sys.exit("Node.js 22 or later is required.")
    selected = set(sys.argv[1:])
    all_jobs = [j for j in jobs() if not selected or j[0] in selected]
    unknown = selected - {j[0] for j in all_jobs}
    if unknown:
        sys.exit("Unknown image: " + ", ".join(sorted(unknown)))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        manifest = []
        for i, (_, w, h, _, page) in enumerate(all_jobs):
            src = tmp / (str(i) + ".html")
            src.write_text(page, encoding="utf-8")
            manifest.append(
                {"url": src.as_uri(), "png": str(tmp / (str(i) + ".png")), "width": w, "height": h}
            )
        listing = tmp / "jobs.json"
        listing.write_text(json.dumps(manifest), encoding="utf-8")
        subprocess.run(
            [node, str(ROOT / "scripts" / "render_images.mjs"), browser, str(listing)],
            check=True,
            timeout=180,
        )
        for (name, w, h, scale, _), item in zip(all_jobs, manifest, strict=True):
            with Image.open(item["png"]) as im:
                im = im.convert("RGB")
                size = (w * scale, h * scale)
                if im.size != size:
                    im = im.resize(size, Image.Resampling.LANCZOS)
                dest = DOCS / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                im.quantize(
                    colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE
                ).save(dest, optimize=True)
            print(str(dest.relative_to(ROOT)), size[0], size[1])


if __name__ == "__main__":
    main()
