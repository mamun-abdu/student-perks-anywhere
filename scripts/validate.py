#!/usr/bin/env python3
"""Validate entries in data/perks.json."""

import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(__file__).resolve().parent.parent / "data" / "perks.json"
FIELDS = [
    "id",
    "section",
    "name",
    "url",
    "get",
    "who",
    "proof",
    "proof_types",
    "card",
    "card_required",
    "difficulty",
    "price",
    "value",
    "claim",
    "notes",
    "status",
    "last_verified",
]
OPTIONAL = {"sub", "featured", "sources", "top", "top_reason"}
GITHUB_PACK = "https://education.github.com/pack"


def text(value):
    return isinstance(value, str) and bool(value.strip())


def normalized(value):
    return " ".join(value.split()).casefold()


def https_url(value):
    if not text(value) or not value.startswith("https://") or any(c.isspace() for c in value):
        return False
    try:
        parts = urlsplit(value)
        return bool(parts.hostname) and (parts.port is None or parts.port > 0)
    except ValueError:
        return False


def url_key(value):
    parts = urlsplit(value)
    host = parts.netloc.lower().removeprefix("www.")
    return host, parts.path.rstrip("/"), parts.query


def valid_date(value):
    if value == "unverified":
        return True
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validate(data):
    if not isinstance(data, dict):
        return ["data must be a JSON object"]
    maps = ["statuses", "card_options", "difficulties", "prices", "proof_types"]
    errors = [
        f"missing or invalid {k}"
        for k in ["perks", "sections", "left_out"]
        if not isinstance(data.get(k), list)
    ]
    errors += [f"missing or invalid {k}" for k in maps if not isinstance(data.get(k), dict)]
    if not text(data.get("checked")):
        errors.append("missing or invalid checked")
    if errors:
        return errors
    for s in data["sections"]:
        if not isinstance(s, dict) or not text(s.get("id")) or not text(s.get("title")):
            return ["invalid section"]
        subs = s.get("subsections", [])
        if not isinstance(subs, list) or any(
            not isinstance(x, dict) or not text(x.get("id")) or not text(x.get("title"))
            for x in subs
        ):
            return [f"{s['id']}: invalid subsections"]

    sections = {s["id"]: s for s in data["sections"]}
    ids, names, urls = {}, {}, {}
    for i, p in enumerate(data["perks"]):
        if not isinstance(p, dict):
            errors.append(f"perks[{i}]: entry must be an object")
            continue
        pid = p.get("id") if text(p.get("id")) else f"perks[{i}]"

        def error(message, pid=pid):
            errors.append(f"{pid}: {message}")

        for f in FIELDS:
            if f not in p or p[f] in (None, "", []):
                error(f"missing {f}")
            elif f != "proof_types" and not text(p[f]):
                error(f"{f} must be a non-empty string")
        for f in sorted(set(p) - set(FIELDS) - OPTIONAL):
            error(f"unknown field {f}")
        if text(p.get("id")) and not re.fullmatch(r"[a-z0-9-]+", p["id"]):
            error("id must contain only lowercase letters, digits and hyphens")

        checks = [
            ("section", sections),
            ("status", data["statuses"]),
            ("card_required", data["card_options"]),
            ("difficulty", data["difficulties"]),
            ("price", data["prices"]),
        ]
        for f, allowed in checks:
            if text(p.get(f)) and p[f] not in allowed:
                error(f"unknown {f}")
        section = sections.get(p["section"]) if text(p.get("section")) else None
        if section is not None:
            subs = [x["id"] for x in section.get("subsections", [])]
            if p.get("sub") not in (subs or [None]):
                error("unknown or missing sub")
        if "proof_types" in p:
            proofs = p["proof_types"]
            if not isinstance(proofs, list):
                error("proof_types must be a non-empty list")
            elif any(not isinstance(t, str) or t not in data["proof_types"] for t in proofs):
                error("unknown proof type")
            elif len(set(proofs)) != len(proofs):
                error("duplicate proof type")
        if "url" in p and text(p["url"]) and not https_url(p["url"]):
            error("url must be https")
        if (
            "last_verified" in p
            and p["last_verified"] not in (None, "", [])
            and not valid_date(p["last_verified"])
        ):
            error('last_verified must be YYYY-MM-DD or "unverified"')
        for f in ("top", "featured"):
            if f in p and (type(p[f]) is not int or p[f] < 1):
                error(f"{f} must be a positive integer")
        if ("top" in p) != ("top_reason" in p):
            error("top and top_reason must be set together")
        elif "top_reason" in p and not text(p["top_reason"]):
            error("top_reason must be a non-empty string")
        if "sources" in p and (
            not isinstance(p["sources"], list) or not all(https_url(u) for u in p["sources"])
        ):
            error("sources must be a list of https URLs")

        for f, seen in (("id", ids), ("name", names)):
            if text(p.get(f)):
                key = normalized(p[f])
                if key in seen:
                    error(f"duplicate {f} (also {seen[key]})")
                else:
                    seen[key] = pid
        if https_url(p.get("url")):
            key = url_key(p["url"])
            previous = urls.setdefault(key, [])
            # Several GitHub Student Developer Pack offers share the pack's page.
            for other in previous:
                shared_pack = (
                    key == url_key(GITHUB_PACK)
                    and is_pack_entry(p)
                    and is_pack_entry(other)
                    and text(p.get("get"))
                    and text(other.get("get"))
                    and normalized(p["get"]) != normalized(other["get"])
                )
                if not shared_pack:
                    error(f"duplicate url (also {other.get('id')})")
                    break
            previous.append(p)

    for i, x in enumerate(data["left_out"]):
        if not isinstance(x, dict) or not all(text(x.get(f)) for f in ("name", "url", "why")):
            errors.append(f"left_out[{i}]: name, url and why are required")
            continue
        if not https_url(x["url"]):
            errors.append(f"{x['name']}: url must be https")
        if "myth" in x and not text(x.get("claim")):
            errors.append(f"{x['name']}: myth needs a claim")
        if "myth" in x and type(x["myth"]) is not int:
            errors.append(f"{x['name']}: myth must be an integer")
    return errors


def is_pack_entry(p):
    return p.get("id") == "github-pack" or (
        isinstance(p.get("proof_types"), list) and "github" in p["proof_types"]
    )


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"{path}: {e}")
    errors = validate(data)
    if errors:
        sys.exit("\n".join(errors))
    print(f"{path.name}: {len(data['perks'])} entries valid")


if __name__ == "__main__":
    main()
