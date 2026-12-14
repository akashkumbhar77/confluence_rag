"""In-memory Confluence used by tests. Behaves like the REST client from the engine's view."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import markdown

from rag.confluence.models import Page, PageSummary, Space

SEED_DIR = Path(__file__).parent / "fixtures" / "seed"


@dataclass
class FakePage:
    id: str
    space_key: str
    title: str
    body: str
    parent_id: str | None = None
    version: int = 1
    modified: datetime = field(default_factory=lambda: datetime.now(timezone.utc) - timedelta(days=30))
    restricted: bool = False
    deleted: bool = False


class FakeConfluence:
    def __init__(self) -> None:
        self.spaces: dict[str, Space] = {}
        self.pages: dict[str, FakePage] = {}
        self.calls: list[str] = []
        self._next = 1000

    # ----------------------------------------------------------- setup helpers

    def add_space(self, key: str, name: str) -> Space:
        sp = Space(id=str(len(self.spaces) + 1), key=key, name=name)
        self.spaces[key] = sp
        return sp

    def add_page(self, space_key: str, title: str, body: str, parent_id: str | None = None,
                 restricted: bool = False) -> FakePage:
        self._next += 1
        p = FakePage(str(self._next), space_key, title, body, parent_id, restricted=restricted)
        self.pages[p.id] = p
        return p

    def edit(self, page_id: str, body: str | None = None, title: str | None = None) -> FakePage:
        p = self.pages[page_id]
        if body is not None:
            p.body = body
        if title is not None:
            p.title = title
        p.version += 1
        p.modified = datetime.now(timezone.utc)
        return p

    def delete(self, page_id: str) -> None:
        self.pages[page_id].deleted = True

    @classmethod
    def from_seed(cls) -> "FakeConfluence":
        """Load the Brightleaf demo pages (markdown -> XHTML, like Confluence storage)."""
        fc = cls()
        names = {"HR": "People & HR", "ENG": "Engineering", "IT": "IT Help", "SALES": "Sales & Customer Success"}
        for space_dir in sorted(SEED_DIR.iterdir()):
            fc.add_space(space_dir.name, names.get(space_dir.name, space_dir.name))
            for f in sorted(space_dir.glob("*.md")):
                lines = f.read_text().splitlines()
                title = lines[0].lstrip("# ").strip()
                html = markdown.markdown("\n".join(lines[1:]), extensions=["tables", "fenced_code"])
                fc.add_page(space_dir.name, title, html)
        return fc

    def by_title(self, title: str) -> FakePage:
        return next(p for p in self.pages.values() if p.title == title)

    # ----------------------------------------------------------- ConfluenceSource

    def list_spaces(self, keys: list[str]) -> dict[str, Space]:
        return {k: v for k, v in self.spaces.items() if k in keys}

    def iter_space_pages(self, space: Space):
        for p in self.pages.values():
            if p.space_key == space.key and not p.deleted:
                yield PageSummary(p.id, p.title, p.version, p.parent_id, p.space_key)

    def get_page(self, page_id: str) -> Page | None:
        self.calls.append(f"get_page:{page_id}")
        p = self.pages.get(page_id)
        if p is None or p.deleted:
            return None
        sp = self.spaces[p.space_key]
        return Page(id=p.id, title=p.title, space_key=sp.key, space_name=sp.name, version=p.version,
                    last_modified=p.modified, parent_id=p.parent_id, body_storage=p.body,
                    url=f"https://example.atlassian.net/wiki/spaces/{sp.key}/pages/{p.id}")

    def is_read_restricted(self, page_id: str) -> bool:
        p = self.pages.get(page_id)
        return bool(p and p.restricted)

    def search_modified_since(self, space_keys: list[str], since: datetime) -> list[str]:
        return [p.id for p in self.pages.values()
                if p.space_key in space_keys and not p.deleted and p.modified >= since]
