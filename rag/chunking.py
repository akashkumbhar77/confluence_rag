"""Heading-aware chunking with stable chunk IDs.

* Chunks never cross a heading boundary, so an edit to one section only changes that
  section's chunks (and only those get re-embedded).
* chunk_id = <page_id>:<hash of heading path>:<n>, stable across edits elsewhere on the page.
* Large tables are split by rows and every piece repeats the header row.
* The text we embed carries the page title, breadcrumb and heading, so a chunk like
  "10 days per year" still knows it is about sick leave in the HR space.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from .confluence.convert import Block, Section, render_table

_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    heading_path: str
    ordinal: int
    content: str       # what we show and cite
    search_text: str   # what we embed and keyword-index (content + context header)
    content_hash: str


@dataclass(frozen=True)
class PageContext:
    page_id: str
    title: str
    space_name: str
    breadcrumb: tuple[str, ...] = ()
    labels: tuple[str, ...] = ()


def _split_long_text(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    parts, cur = [], ""
    pieces = _SENTENCE.split(text) if "\n" not in text else text.split("\n")
    for piece in pieces:
        if len(piece) > max_chars:  # one enormous sentence/line: hard wrap
            for i in range(0, len(piece), max_chars):
                parts.append(piece[i:i + max_chars])
            continue
        sep = "\n" if "\n" in text else " "
        if cur and len(cur) + len(piece) + 1 > max_chars:
            parts.append(cur)
            cur = piece
        else:
            cur = f"{cur}{sep}{piece}" if cur else piece
    if cur:
        parts.append(cur)
    return parts


def _split_block(block: Block, max_chars: int) -> list[str]:
    if len(block.text) <= max_chars:
        return [block.text]
    if block.kind == "table" and block.header and block.rows:
        pieces, rows = [], []
        for row in block.rows:
            candidate = render_table(block.header, rows + [row])
            if rows and len(candidate) > max_chars:
                pieces.append(render_table(block.header, rows))
                rows = [row]
            else:
                rows.append(row)
        if rows:
            pieces.append(render_table(block.header, rows))
        return pieces
    return _split_long_text(block.text, max_chars)


def _context_header(ctx: PageContext, path: tuple[str, ...]) -> str:
    lines = [f"Page: {ctx.title}", f"Space: {ctx.space_name}"]
    if ctx.breadcrumb:
        lines.append("Location: " + " > ".join(ctx.breadcrumb))
    if path:
        lines.append("Section: " + " > ".join(path))
    return "\n".join(lines)


def chunk_page(
    ctx: PageContext,
    sections: list[Section],
    *,
    target_chars: int = 1400,
    max_chars: int = 2200,
    embed_model: str = "",
    doc_prefix: str = "",
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in sections:
        path_str = " > ".join(section.path)
        path_key = hashlib.sha1(path_str.encode()).hexdigest()[:10]
        pieces: list[str] = []
        cur = ""
        for block in section.blocks:
            for part in _split_block(block, max_chars):
                if cur and len(cur) + len(part) + 2 > target_chars:
                    pieces.append(cur)
                    cur = part
                else:
                    cur = f"{cur}\n\n{part}" if cur else part
        if cur:
            pieces.append(cur)

        header = _context_header(ctx, section.path)
        for n, content in enumerate(pieces):
            search_text = f"{header}\n\n{content}"
            key = f"{embed_model}\n{doc_prefix}" if doc_prefix else embed_model
            digest = hashlib.sha256(f"{key}\n{search_text}".encode()).hexdigest()
            chunks.append(
                Chunk(
                    chunk_id=f"{ctx.page_id}:{path_key}:{n}",
                    heading_path=path_str,
                    ordinal=n,
                    content=content,
                    search_text=search_text,
                    content_hash=digest,
                )
            )
    # The same heading can appear twice on one page; keep IDs unique.
    seen: dict[str, int] = {}
    unique: list[Chunk] = []
    for c in chunks:
        k = seen.get(c.chunk_id, 0)
        seen[c.chunk_id] = k + 1
        if k:
            c = Chunk(f"{c.chunk_id}.{k}", c.heading_path, c.ordinal, c.content, c.search_text, c.content_hash)
        unique.append(c)
    return unique
