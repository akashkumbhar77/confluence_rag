"""Publish the Markdown pages in content/history/ to Confluence.

Create-only: a page whose title already exists in the space is skipped, never overwritten.
File format: each page starts with a line "@@@ SPACE | Parent title | Page title".
[[Page title]] becomes a Confluence page link.

  python content/publish.py            check the drafts only
  python content/publish.py --publish  create the missing pages
"""
from __future__ import annotations

import datetime as dt
import html
import re
import sys
from pathlib import Path

import markdown

from rag.config import Settings
from rag.confluence.client import ConfluenceClient

LABEL = "history-2026"
LINK = re.compile(r"\[\[([^\]]+)\]\]")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
DATE = re.compile(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]* (\d{1,2}) (%s)[a-z]*(?: (20\d\d))?" % "|".join(MONTHS))


def load() -> list[dict]:
    pages = []
    for f in sorted(Path(__file__).parent.glob("history/*.md")):
        for part in re.split(r"^@@@ ", f.read_text(), flags=re.M)[1:]:
            head, body = part.split("\n", 1)
            space, parent, title = [x.strip() for x in head.split(" | ")]
            pages.append({"space": space, "parent": parent, "title": title, "body": body.strip()})
    return pages


def to_storage(md: str, space: str, where: dict[str, str], existing: set[str]) -> str:
    out = markdown.markdown(md, extensions=["tables", "sane_lists"], output_format="xhtml")

    def link(m: re.Match) -> str:
        title = html.unescape(m.group(1))
        if title not in existing:  # not created yet: plain text now, linked in the second pass
            return html.escape(title, quote=False)
        target = where[title]
        key = "" if target == space else f' ri:space-key="{target}"'
        return (f'<ac:link><ri:page{key} ri:content-title="{html.escape(title, quote=True)}" />'
                f"<ac:link-body>{html.escape(title, quote=False)}</ac:link-body></ac:link>")

    return LINK.sub(link, out)


def check(pages: list[dict], where: dict[str, str]) -> list[str]:
    errors = []
    for p in pages:
        if p["parent"] not in where:
            errors.append(f"{p['title']}: unknown parent {p['parent']}")
        for t in LINK.findall(p["body"]):
            if t not in where:
                errors.append(f"{p['title']}: broken link [[{t}]]")
        for day, d, mon, year in DATE.findall(p["body"]):
            date = dt.date(int(year or 2026), MONTHS.index(mon) + 1, int(d))
            if date.strftime("%a") != day:
                errors.append(f"{p['title']}: {day} {d} {mon} {year or 2026} is a {date:%a}")
        # A list directly under a paragraph line is not parsed as a list by Markdown.
        lines = p["body"].split("\n")
        for a, b in zip(lines, lines[1:]):
            if re.match(r"(- |\d+\. |\|)", b) and a.strip() and not re.match(r"(- |\d+\. |\||  )", a):
                errors.append(f"{p['title']}: missing blank line before {b[:40]!r}")
    return errors


def main() -> int:
    pages = load()
    c = ConfluenceClient(Settings())
    spaces = c.list_spaces(sorted({p["space"] for p in pages}))
    ids = {(k, s.title): s.id for k, sp in spaces.items() for s in c.iter_space_pages(sp)}
    where = {t: k for k, t in ids} | {p["title"]: p["space"] for p in pages}

    errors = check(pages, where)
    print(f"{len(pages)} pages drafted, {sum((p['space'], p['title']) in ids for p in pages)} already exist")
    if errors:
        print("\n".join(errors))
        return 1
    if "--publish" not in sys.argv:
        return 0

    created, relink = 0, []
    for p in pages:
        key = (p["space"], p["title"])
        if key in ids:
            continue
        r = c._request("POST", "/api/v2/pages", json={
            "spaceId": spaces[p["space"]].id, "status": "current", "title": p["title"],
            "parentId": ids[(p["space"], p["parent"])],
            "body": {"representation": "storage", "value": to_storage(p["body"], p["space"], where, {t for _, t in ids})}})
        if r.status_code >= 400:
            print(f"FAILED {p['title']}: {r.status_code} {r.text[:400]}")
            return 1
        if any(t not in {t for _, t in ids} for t in LINK.findall(p["body"])):
            relink.append(p)
        ids[key] = str(r.json()["id"])
        created += 1
        r = c._request("POST", f"/rest/api/content/{ids[key]}/label", json=[{"prefix": "global", "name": LABEL}])
        if r.status_code >= 400:
            print(f"label failed on {p['title']}: {r.status_code}")
    print(f"created {created} pages")

    # Second pass, only for pages created in this run: add links to pages that did not exist yet.
    for p in relink:
        pid = ids[(p["space"], p["title"])]
        r = c._request("PUT", f"/api/v2/pages/{pid}", json={
            "id": pid, "status": "current", "title": p["title"], "version": {"number": 2, "message": "Add page links"},
            "body": {"representation": "storage", "value": to_storage(p["body"], p["space"], where, {t for _, t in ids})}})
        if r.status_code >= 400:
            print(f"relink failed on {p['title']}: {r.status_code} {r.text[:200]}")
    print(f"linked {len(relink)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
