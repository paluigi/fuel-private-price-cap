"""Check the bibliography against Crossref.

Every entry of `adoption/literature/references.bib` that carries a DOI is
compared field by field with the Crossref record (title, authors, year,
journal, volume, issue, pages). A DOI that Crossref does not know is looked
up in DataCite, where institutional publishers register theirs, and its
title and year are compared there; a DOI of a registry with no public record
(the Publications Office of the European Union) must at least resolve at
doi.org. Entries without a DOI are searched by
title and first author; when Crossref holds a close match its DOI is
proposed. The report is `revision/v3/facts/crossref_report.csv`; the raw
records are cached in `revision/v3/sources/crossref/` so that a re-run
does not query the API again.

Exit code 1 when an entry cited in the paper has a field that differs from
Crossref, or a DOI that Crossref does not know. Two kinds of difference are
reported as warnings and never fail the check: the journal name (either
source may abbreviate or spell it out) and later authors' surnames when
the first author and the number of authors agree (Crossref often shortens
compound surnames). Entries that the paper does not cite are reported but
do not fail the check.

Usage (repository root): uv run python -I revision/check_references.py
"""

from __future__ import annotations

import csv
import difflib
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIB = ROOT / "adoption" / "literature" / "references.bib"
PAPER = ROOT / "adoption" / "paper.tex"
REPORT = ROOT / "revision" / "v3" / "facts" / "crossref_report.csv"
CACHE = ROOT / "revision" / "v3" / "sources" / "crossref"
API = "https://api.crossref.org/works"
DATACITE = "https://api.datacite.org/dois"
UA = "fuel-price-cap-paper-reference-check (urllib)"


# ------------------------------------------------------------------ bib parsing
def parse_bib(text: str) -> dict[str, dict[str, str]]:
    """key -> {field: value}; braces inside values are kept balanced."""
    entries: dict[str, dict[str, str]] = {}
    pos = 0
    while True:
        at = text.find("@", pos)
        if at < 0:
            break
        kind = re.match(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text[at:])
        if not kind:
            pos = at + 1
            continue
        key, i = kind.group(2), at + kind.end()
        fields: dict[str, str] = {}
        n = len(text)
        while i < n:
            while i < n and text[i] in " \t\r\n,":
                i += 1
            if i >= n or text[i] == "}":
                break
            name = re.match(r"[\w\-]+", text[i:]).group(0)
            i += len(name)
            while i < n and text[i] in " \t\r\n":
                i += 1
            if text[i] != "=":
                raise ValueError(f"{key}: expected '=' after field {name}")
            i += 1
            while i < n and text[i] in " \t\r\n":
                i += 1
            if text[i] == "{":
                depth, start = 1, i + 1
                i += 1
                while i < n and depth:
                    depth += text[i] == "{"
                    depth -= text[i] == "}"
                    i += 1
                value = text[start : i - 1]
            elif text[i] == '"':
                start = i + 1
                i = text.index('"', start) + 1
                value = text[start : i - 1]
            else:
                start = i
                while i < n and text[i] not in ",}\n":
                    i += 1
                value = text[start:i].strip()
            fields[name.lower()] = " ".join(value.split())
        entries[key] = fields
        pos = i
    return entries


def families(author_field: str) -> list[str]:
    out = []
    for name in author_field.split(" and "):
        name = name.strip()
        if "," in name:
            out.append(name.split(",")[0].strip())
        else:
            tokens = name.split()
            # the family name is the last token, preceded by any lowercase
            # particle (van der Geest); given names come first
            k = len(tokens) - 1
            while k > 0 and tokens[k - 1][:1].islower():
                k -= 1
            out.append(" ".join(tokens[k:]))
    return out


def fold(s: str) -> str:
    """Lower case, no diacritics, letters and digits only."""
    s = re.sub(r"<[^>]+>", "", s)  # Crossref titles carry markup such as <sup>*</sup>
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.replace("&amp;", " and ").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def pages(text: str) -> str:
    return re.sub(r"[^0-9]+", "-", text).strip("-")


# -------------------------------------------------------------------- crossref
def get_json(url: str, tries: int = 6) -> dict:
    """A JSON document of Crossref. A rate limit (429) or a server error is
    retried after the pause the service asks for, then after a growing one."""
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30
            ) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
            time.sleep(float(err.headers.get("Retry-After", 5 * 2**attempt)))
    raise RuntimeError(f"Crossref did not answer {url}")


def fetch_datacite(doi: str) -> dict | None:
    """The attributes of a DOI in DataCite (cached), None when DataCite does
    not know it."""
    path = CACHE / f"datacite_{re.sub(r'[^A-Za-z0-9._-]+', '_', doi)}.json"
    if path.exists():
        record = json.loads(path.read_text())
        return (record or {}).get("data", {}).get("attributes")
    try:
        record = get_json(f"{DATACITE}/{urllib.parse.quote(doi, safe='')}")
    except urllib.error.HTTPError as err:
        if err.code == 404:
            path.write_text(json.dumps(None))
            return None
        raise
    time.sleep(0.2)
    path.write_text(json.dumps(record))
    return record["data"]["attributes"]


def resolves(doi: str) -> str:
    """The address a DOI resolves to at doi.org (cached), an empty string
    when it does not resolve."""
    path = CACHE / f"resolve_{re.sub(r'[^A-Za-z0-9._-]+', '_', doi)}.json"
    if path.exists():
        return json.loads(path.read_text())["url"]
    try:
        with urllib.request.urlopen(
            urllib.request.Request(
                f"https://doi.org/{doi}", headers={"User-Agent": UA}
            ),
            timeout=30,
        ) as r:
            url = r.geturl() if r.status == 200 else ""
    except urllib.error.HTTPError, urllib.error.URLError:
        url = ""
    path.write_text(json.dumps({"url": url}))
    return url


def fetch(doi: str) -> dict | None:
    """Crossref record of a DOI (cached), None when Crossref does not know it."""
    CACHE.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", doi)
    path = CACHE / f"{safe}.json"
    if path.exists():
        record = json.loads(path.read_text())
        return record if "message" in record else None
    url = f"{API}/{urllib.parse.quote(doi, safe='')}"
    try:
        record = get_json(url)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            path.write_text(json.dumps({"status": "not found", "doi": doi}))
            return None
        raise
    time.sleep(0.2)  # polite pool
    path.write_text(json.dumps(record))
    return record


def search(title: str, author: str) -> list[dict]:
    query = urllib.parse.urlencode(
        {"query.bibliographic": f"{title} {author}", "rows": 5}
    )
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", f"search {title} {author}")[:120]
    path = CACHE / f"{safe}.json"
    if path.exists():
        return json.loads(path.read_text())
    items = get_json(f"{API}?{query}")["message"]["items"]
    time.sleep(0.2)
    path.write_text(json.dumps(items))
    return items


def years(message: dict) -> set[int]:
    out = set()
    for field in ("issued", "published-print", "published-online", "created"):
        for part in message.get(field, {}).get("date-parts", []):
            if part and part[0]:
                out.add(int(part[0]))
    return out


def compare(key: str, entry: dict[str, str], message: dict) -> list[dict]:
    """One row per field with its status: match or mismatch; `crossref`
    always carries the value Crossref holds (empty when it gives none)."""

    def same_pages(a: str, b: str) -> bool:
        """Equal ranges; older records register the first page only."""
        return pages(a) == pages(b) or pages(a).split("-")[0] == pages(b)

    checks: list[tuple[str, str, str, bool]] = []
    bib_title, cr_title = entry.get("title", ""), " ".join(message.get("title") or [""])
    checks.append(("title", bib_title, cr_title, fold(bib_title) == fold(cr_title)))
    bib_auth, cr_auth = families(entry.get("author", "")), [
        a.get("family", "") for a in message.get("author", [])
    ]
    bib_fam, cr_fam = [fold(a) for a in bib_auth], [fold(a) for a in cr_auth]
    same_authors = bool(cr_fam) and bib_fam == cr_fam
    # Crossref often shortens a compound surname (Contin-Pilart to Contin):
    # the same first author and the same number of authors is a warning
    first_agrees = (
        bool(bib_fam and cr_fam)
        and (bib_fam[0].startswith(cr_fam[0]) or cr_fam[0].startswith(bib_fam[0]))
        and min(len(cr_fam[0]), 4) >= 4
    )
    checks.append(
        ("authors", " and ".join(bib_auth), " and ".join(cr_auth), same_authors)
    )
    author_warning = not same_authors and first_agrees and len(bib_fam) == len(cr_fam)
    cr_years = years(message)
    checks.append(
        (
            "year",
            entry.get("year", ""),
            ", ".join(map(str, sorted(cr_years))),
            int(entry.get("year", "0")) in cr_years,
        )
    )
    cr_pages = message.get("page") or message.get("article-number") or ""
    if entry.get("pages"):
        checks.append(
            ("pages", entry["pages"], cr_pages, same_pages(entry["pages"], cr_pages))
        )
    for bib_field, cr_field in (("volume", "volume"), ("number", "issue")):
        if entry.get(bib_field):
            checks.append(
                (
                    bib_field,
                    entry[bib_field],
                    message.get(cr_field) or "",
                    entry[bib_field] == (message.get(cr_field) or ""),
                )
            )
    # journal names are abbreviated or spelled out in either source: a
    # difference is reported as a warning and never fails the check
    cr_journal = " ".join(message.get("container-title") or [])
    bib_journal = entry.get("journal") or entry.get("booktitle", "")
    close = difflib.SequenceMatcher(None, fold(bib_journal), fold(cr_journal)).ratio()
    checks.append(("journal", bib_journal, cr_journal, close >= 0.5 or not cr_journal))
    return [
        {
            "key": key,
            "doi": message.get("DOI", ""),
            "field": field,
            "bib": bib,
            "crossref": crossref,
            "status": "match" if ok or not crossref else "mismatch",
            "severity": (
                "warning"
                if field == "journal" or (field == "authors" and author_warning)
                else "error"
            ),
        }
        for field, bib, crossref, ok in checks
    ]


def main() -> int:
    entries = parse_bib(BIB.read_text())
    cited: set[str] = set()
    for group in re.findall(r"\\(?:paren|text)?cite\{([^}]+)\}", PAPER.read_text()):
        cited.update(k.strip() for k in group.split(","))
    unknown = sorted(cited - set(entries))
    if unknown:
        print(f"FAIL cited keys missing from the bib: {unknown}")
    rows: list[dict] = []
    for key, entry in entries.items():
        if entry.get("doi"):
            record = fetch(entry["doi"])
            if record is None:
                # a DOI outside Crossref: DataCite gives a title and a year
                attributes = fetch_datacite(entry["doi"]) or {}
                held = " ".join(
                    t.get("title", "") for t in attributes.get("titles", [])
                )
                same = bool(held) and fold(held) == fold(entry.get("title", ""))
                year = attributes.get("publicationYear")
                if same and int(entry.get("year", "0")) == year:
                    rows.append(
                        {
                            "key": key,
                            "doi": entry["doi"],
                            "field": "doi (datacite)",
                            "bib": f"{entry.get('title', '')} ({entry.get('year', '')})",  # noqa: E501
                            "crossref": f"{held} ({year})",
                            "status": "match",
                            "severity": "info",
                        }
                    )
                    continue
                target = resolves(entry["doi"])
                rows.append(
                    {
                        "key": key,
                        "doi": entry["doi"],
                        "field": "doi",
                        "bib": entry.get("title", ""),
                        "crossref": (
                            f"resolves to {target}"
                            if target
                            else "neither registry knows it"
                        ),
                        "status": "resolves" if target else "not in crossref",
                        "severity": "info" if target else "error",
                    }
                )
                continue
            rows.extend(compare(key, entry, record["message"]))
        else:
            best, best_ratio = None, 0.0
            for item in search(
                entry.get("title", ""), (families(entry.get("author", "")) or [""])[0]
            ):
                ratio = difflib.SequenceMatcher(
                    None,
                    fold(entry.get("title", "")),
                    fold(" ".join(item.get("title") or [""])),
                ).ratio()
                if ratio > best_ratio:
                    best, best_ratio = item, ratio
            rows.append(
                {
                    "key": key,
                    "doi": best.get("DOI", "") if best and best_ratio >= 0.9 else "",
                    "field": "no doi in the bib",
                    "bib": entry.get("title", ""),
                    "crossref": (
                        f"{best.get('DOI')} (title similarity {best_ratio:.2f})"
                        if best
                        else "no candidate"
                    ),
                    "status": "proposal" if best and best_ratio >= 0.9 else "no match",
                    "severity": "info",
                }
            )
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT, "w", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["key", "doi", "field", "bib", "crossref", "status", "severity"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"{len(entries)} entries, {sum(bool(e.get('doi')) for e in entries.values())} "
        f"with a DOI, "
        f"{len(cited)} cited in the paper; report: {REPORT.relative_to(ROOT)}"
    )
    checked = [r for r in rows if r["field"] != "no doi in the bib"]
    print(
        f"{sum(r['status'] == 'match' for r in checked)} field matches, "
        f"{sum(r['status'] == 'mismatch' for r in checked)} mismatches, "
        f"{sum(r['status'] == 'match' and r['crossref'] == '' for r in checked)} "
        f"fields Crossref does not give, "
        f"{sum(r['status'] == 'not in crossref' for r in checked)} DOIs unknown to "
        f"Crossref"
    )
    for r in checked:
        if r["status"] == "match":
            continue
        mark = (
            ("FAIL" if r["severity"] == "error" else "warn")
            if r["key"] in cited
            else "note"
        )
        print(
            f"{mark:4s} {r['key']:18s} {r['field']:8s} [{r['status']}] bib: "
            f"{r['bib'][:60]!r} | crossref: {r['crossref'][:60]!r}"
        )
    for r in (r for r in rows if r["field"] == "no doi in the bib"):
        print(f"info {r['key']:18s} no DOI in the bib: {r['crossref']}")
    failed = bool(unknown) or any(
        r["key"] in cited
        and r["status"] in ("mismatch", "not in crossref")
        and r["severity"] == "error"
        for r in rows
    )
    print(
        "reference check failed" if failed else "every cited entry agrees with Crossref"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
