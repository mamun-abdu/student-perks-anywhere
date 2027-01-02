#!/usr/bin/env python3
"""Check every URL in data/perks.json and report broken links."""

import argparse
import html
import http.client
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from functools import partial
from urllib.parse import quote, urlsplit, urlunsplit

import perks
from validate import validate

TIMEOUT = 15
ATTEMPTS = 3
WORKERS = 12
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


@dataclass
class Result:
    status: int | str
    kind: str


def collect(data):
    """Return each URL and the names of the entries that use it."""
    found = defaultdict(list)

    def walk(value, name):
        if isinstance(value, dict):
            name = value.get("name") or value.get("title") or name
            for child in value.values():
                walk(child, name)
        elif isinstance(value, list):
            for child in value:
                walk(child, name)
        elif isinstance(value, str):
            for match in re.findall(r'https?://[^\s<>"\']+', value):
                if name not in found[match]:
                    found[match].append(name)

    walk(data, "List data")
    return dict(found)


def classify(status):
    if isinstance(status, int):
        if 200 <= status < 400:
            return "ok"
        if status in (401, 403, 408, 429) or status >= 500:
            # Access restrictions, rate limits and temporary outages don't mean a page is gone.
            return "unverified"
        return "broken"
    if status in ("DNSError", "Invalid URL", "ConnectionRefusedError"):
        return "broken"
    return "unverified"


def request(url, method):
    try:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            return Result("Invalid URL", "broken")
        host = parts.netloc
        if not host.isascii():
            host = host.encode("idna").decode("ascii")
        encoded = urlunsplit(
            (
                parts.scheme,
                host,
                quote(parts.path, safe="/%:@!$&'()*+,;=-._~"),
                quote(parts.query, safe="/%?:@!$&'()*+,;=-._~"),
                "",
            )
        )
        req = urllib.request.Request(encoded, headers=HEADERS, method=method)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            return Result(response.status, classify(response.status))
    except urllib.error.HTTPError as e:
        e.close()
        return Result(e.code, classify(e.code))
    except urllib.error.URLError as e:
        status = error_name(e.reason)
    except ValueError:
        return Result("Invalid URL", "broken")
    except (OSError, http.client.HTTPException) as e:
        status = error_name(e)
    return Result(status, classify(status))


def error_name(error):
    if isinstance(error, socket.gaierror):
        return "DNSTemporaryError" if error.errno == socket.EAI_AGAIN else "DNSError"
    if isinstance(error, str):
        return "ConnectionError"
    return type(error).__name__


def retryable(result):
    if result.kind == "ok" or result.status in ("Invalid URL", "SSLCertVerificationError"):
        return False
    if isinstance(result.status, int):
        return result.status in (408, 429, 500, 502, 503, 504)
    return True


def check(url):
    return run_check(url)


def run_check(url, use_head=True):
    if use_head:
        result = request(url, "HEAD")
        if result.kind == "ok":
            return result
    for attempt in range(ATTEMPTS):
        result = request(url, "GET")
        if not retryable(result) or attempt == ATTEMPTS - 1:
            break
        time.sleep(2**attempt)
    return result


def cell(value):
    return html.escape(str(value), quote=True).replace("|", "&#124;").replace("\n", " ")


def summarize(found, results):
    counts = Counter(r.kind for r in results.values())
    lines = [
        "## Link check",
        "",
        f"{len(results)} links checked: {counts['ok']} working, "
        f"{counts['broken']} broken, {counts['unverified']} unverified.",
        "",
    ]
    for kind in ("broken", "unverified"):
        rows = sorted(
            (
                (name, url, results[url])
                for url, names in found.items()
                if results[url].kind == kind
                for name in names
            ),
            key=lambda row: (row[0].lower(), row[1]),
        )
        if not rows:
            continue
        if kind == "broken":
            lines += [
                "### Broken links",
                "",
                "Open each link in a browser and fix or remove the entry in data/perks.json. "
                "See MAINTAINING.md.",
                "",
            ]
        else:
            lines += [
                f"<details><summary>Unverified links ({counts['unverified']})</summary>",
                "",
                "These sites refused or limited the request, had a certificate problem, or did not respond in time. "
                "They usually still open in a browser.",
                "",
            ]
        lines += ["| Perk | URL | Status |", "| --- | --- | --- |"]
        for name, url, result in rows:
            lines.append(
                f'| {cell(name)} | <a href="{cell(url)}">{cell(url)}</a> | {cell(result.status)} |'
            )
        lines.append("")
        if kind == "unverified":
            lines += ["</details>", ""]
    return "\n".join(lines)


def stamp(data, results):
    today = date.today().isoformat()
    for p in data["perks"]:
        p["last_verified"] = today if results[p["url"]].status == 200 else "unverified"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update-dates",
        action="store_true",
        help="record today's date for perk links that return HTTP 200; mark others unverified",
    )
    args = parser.parse_args()
    data = json.loads(perks.DATA.read_text(encoding="utf-8"))
    checker = check
    if args.update_dates:
        found = {}
        checker = partial(run_check, use_head=False)
        for p in data["perks"]:
            found.setdefault(p["url"], []).append(p["name"])
    else:
        perks.load()
        found = collect(data)
    if not found:
        sys.exit("No links found in data/perks.json")
    with ThreadPoolExecutor(WORKERS) as pool:
        results = dict(zip(found, pool.map(checker, found), strict=True))
    for url, result in results.items():
        if result.kind != "ok":
            print(f"{result.kind:10} {result.status}  {url}")
    counts = Counter(r.kind for r in results.values())
    print(
        f"{len(results)} links: {counts['ok']} working, "
        f"{counts['broken']} broken, {counts['unverified']} unverified"
    )
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for url, result in results.items():
            if result.kind == "unverified":
                message = f"{url}: {result.status}"
                message = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
                print(f"::warning::{message}")
    if args.update_dates:
        stamp(data, results)
        errors = validate(data)
        if errors:
            sys.exit("\n".join(errors))
        perks.DATA.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        perks.build(check=False)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(summarize(found, results))
    return 1 if counts["broken"] else 0


if __name__ == "__main__":
    sys.exit(main())
