from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Protocol


@dataclass(frozen=True)
class Space:
    id: str
    key: str
    name: str


@dataclass(frozen=True)
class PageSummary:
    """Light page metadata from a space listing (no body)."""

    id: str
    title: str
    version: int
    parent_id: str | None
    space_key: str


@dataclass
class Page:
    id: str
    title: str
    space_key: str
    space_name: str
    version: int
    last_modified: datetime | None
    parent_id: str | None
    body_storage: str
    url: str
    labels: list[str] = field(default_factory=list)


class ConfluenceSource(Protocol):
    """What the sync engine needs from Confluence. The REST client and test fakes implement it."""

    def list_spaces(self, keys: list[str]) -> dict[str, Space]: ...

    def iter_space_pages(self, space: Space) -> Iterable[PageSummary]: ...

    def get_page(self, page_id: str) -> Page | None:
        """Return the current page, or None if it is deleted, trashed or not visible."""
        ...

    def is_read_restricted(self, page_id: str) -> bool:
        """True if the page itself has read restrictions."""
        ...

    def search_modified_since(self, space_keys: list[str], since: datetime) -> list[str]:
        """IDs of pages modified at or after `since` in the given spaces."""
        ...
