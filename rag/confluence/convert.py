"""Convert Confluence storage format (XHTML + ac:/ri: macros) into heading-scoped sections.

Each section keeps its heading path (e.g. ["Leave Policy", "Sick leave"]) and a list of
typed blocks. Tables keep their header and rows so the chunker can split large tables
without losing column names.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, NavigableString, Tag

_WS = re.compile(r"[ \t\r\f\v ]+")
HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
PANEL_MACROS = {"info": "Info", "note": "Note", "warning": "Warning", "tip": "Tip",
                "panel": "", "success": "Note", "error": "Warning"}
TRANSPARENT_MACROS = {"details", "excerpt", "section", "column", "div", "expand", "ui-expand"}
SKIP_MACROS = {"toc", "children", "pagetree", "attachments", "jira", "anchor", "recently-updated",
               "contentbylabel", "livesearch", "gallery", "viewpdf", "include", "excerpt-include",
               "detailssummary", "roadmap", "create-from-template"}
CONTAINER_TAGS = {"div", "section", "article", "ac:layout", "ac:layout-section", "ac:layout-cell",
                  "body", "html", "span", "center"}


@dataclass
class Block:
    kind: str  # text | list | code | table
    text: str
    header: list[str] | None = None
    rows: list[list[str]] | None = None


@dataclass
class Section:
    path: tuple[str, ...]
    blocks: list[Block] = field(default_factory=list)


def _clean(s: str) -> str:
    s = _WS.sub(" ", s)
    s = re.sub(r" *\n *", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def _macro_name(tag: Tag) -> str:
    return (tag.get("ac:name") or "").lower()


def _param(tag: Tag, name: str) -> str:
    for p in tag.find_all("ac:parameter", recursive=False):
        if (p.get("ac:name") or "").lower() == name:
            return p.get_text(" ", strip=True)
    return ""


def inline_text(node) -> str:
    """Flatten inline content to readable text."""
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""
    name = node.name
    if name == "br":
        return "\n"
    if name in ("ac:image", "ac:emoticon", "ac:parameter", "ac:placeholder"):
        return ""
    if name == "ri:user":
        return "@user"
    if name == "time":
        return node.get("datetime") or node.get_text()
    if name == "ac:link":
        body = node.find(["ac:link-body", "ac:plain-text-link-body"])
        if body and body.get_text(strip=True):
            return body.get_text()
        page = node.find("ri:page")
        if page is not None and page.get("ri:content-title"):
            return page["ri:content-title"]
        return node.get_text()
    if name == "ac:structured-macro":
        m = _macro_name(node)
        if m == "status":
            title = _param(node, "title")
            return f"[{title}]" if title else ""
        if m in SKIP_MACROS:
            return ""
        body = node.find(["ac:rich-text-body", "ac:plain-text-body"])
        return inline_text(body) if body else ""
    if name == "code":
        return f"`{node.get_text()}`"
    if name == "a":
        return node.get_text()
    return "".join(inline_text(c) for c in node.children)


def _list_text(tag: Tag, depth: int = 0) -> str:
    ordered = tag.name == "ol"
    lines = []
    n = int(tag.get("start") or 1)
    for li in tag.find_all("li", recursive=False):
        parts, nested = [], []
        for c in li.children:
            if isinstance(c, Tag) and c.name in ("ul", "ol"):
                nested.append(_list_text(c, depth + 1))
            else:
                parts.append(inline_text(c))
        marker = f"{n}." if ordered else "-"
        text = _clean("".join(parts)).replace("\n", " ")
        lines.append(f"{'  ' * depth}{marker} {text}")
        lines.extend(nested)
        n += 1
    return "\n".join(l for l in lines if l.strip())


def _task_list_text(tag: Tag) -> str:
    lines = []
    for task in tag.find_all("ac:task", recursive=False):
        status = task.find("ac:task-status")
        body = task.find("ac:task-body")
        done = status is not None and status.get_text(strip=True) == "complete"
        lines.append(f"- [{'x' if done else ' '}] {_clean(inline_text(body) if body else '')}")
    return "\n".join(lines)


def _table_block(tag: Tag) -> Block | None:
    rows: list[list[str]] = []
    header: list[str] | None = None
    for tr in tag.find_all("tr"):
        cells = tr.find_all(["th", "td"], recursive=False)
        if not cells:
            continue
        values = [_clean(inline_text(c)).replace("\n", "; ").replace("|", "/") for c in cells]
        if header is None and all(c.name == "th" for c in cells):
            header = values
        else:
            rows.append(values)
    if not rows and not header:
        return None
    if header is None and rows:
        header, rows = rows[0], rows[1:]
    return Block("table", render_table(header, rows), header=header, rows=rows)


def render_table(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


class _Builder:
    def __init__(self) -> None:
        self.sections: list[Section] = [Section(())]
        self.stack: list[tuple[int, str]] = []

    def heading(self, level: int, text: str) -> None:
        text = _clean(text).replace("\n", " ")
        if not text:
            return
        while self.stack and self.stack[-1][0] >= level:
            self.stack.pop()
        self.stack.append((level, text))
        self.sections.append(Section(tuple(t for _, t in self.stack)))

    def add(self, block: Block | None) -> None:
        if block and block.text.strip():
            self.sections[-1].blocks.append(block)

    def walk(self, node, prefix: str = "") -> None:
        for child in list(node.children):
            self._node(child, prefix)

    def _text(self, s: str, prefix: str) -> None:
        s = _clean(s)
        if s:
            self.add(Block("text", f"{prefix}{s}" if prefix else s))

    def _node(self, node, prefix: str) -> None:
        if isinstance(node, NavigableString):
            if node.strip():
                self._text(str(node), prefix)
            return
        if not isinstance(node, Tag):
            return
        name = node.name
        if name in HEADINGS:
            self.heading(HEADINGS[name], inline_text(node))
        elif name == "p":
            self._text(inline_text(node), prefix)
        elif name in ("ul", "ol"):
            text = _list_text(node)
            if text:
                self.add(Block("list", f"{prefix}{text}" if prefix else text))
        elif name == "table":
            self.add(_table_block(node))
        elif name == "pre":
            self.add(Block("code", f"```\n{node.get_text().strip()}\n```"))
        elif name == "blockquote":
            self._text(inline_text(node), "> ")
        elif name == "ac:task-list":
            self.add(Block("list", _task_list_text(node)))
        elif name == "ac:structured-macro":
            self._macro(node, prefix)
        elif name in ("hr", "ac:image", "ac:emoticon", "ac:parameter", "script", "style"):
            return
        elif name in CONTAINER_TAGS or name.startswith("ac:") or name.startswith("ri:"):
            self.walk(node, prefix)
        else:
            self._text(inline_text(node), prefix)

    def _macro(self, node: Tag, prefix: str) -> None:
        m = _macro_name(node)
        if m in SKIP_MACROS:
            return
        if m in ("code", "noformat"):
            body = node.find("ac:plain-text-body")
            lang = _param(node, "language")
            if body and body.get_text().strip():
                self.add(Block("code", f"```{lang}\n{body.get_text().strip()}\n```"))
            return
        body = node.find("ac:rich-text-body", recursive=False)
        if m in PANEL_MACROS:
            label = _param(node, "title") or PANEL_MACROS[m]
            if body:
                self.walk(body, f"{label}: " if label else prefix)
            return
        if m in ("expand", "ui-expand"):
            title = _param(node, "title")
            if title:
                self._text(title, prefix)
        if body:
            self.walk(body, prefix)


def storage_to_sections(storage: str) -> list[Section]:
    soup = BeautifulSoup(storage or "", "html.parser")
    b = _Builder()
    b.walk(soup)
    return [s for s in b.sections if s.blocks]


def sections_to_markdown(title: str, sections: list[Section]) -> str:
    out = [f"# {title}"]
    for s in sections:
        if s.path:
            out.append(f"{'#' * min(len(s.path) + 1, 6)} {s.path[-1]}")
        out.extend(b.text for b in s.blocks)
    return "\n\n".join(out)
