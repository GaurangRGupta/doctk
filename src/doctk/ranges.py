"""PDFtk-style page range parsing and resolution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from doctk.errors import RangeError

End = Literal["end"]
PageBound = int | End


@dataclass(frozen=True)
class PageSpan:
    """Inclusive 1-based page span. `end` means last page (unresolved)."""

    start: PageBound
    end: PageBound


def parse_page_ranges(spec: str) -> list[PageSpan]:
    """Parse a range string such as ``1-5,8-end``.

    Bounds stay unresolved: the token ``end`` is kept as ``"end"`` until
    :func:`resolve_page_ranges` knows the document page count.
    """
    if spec is None or not spec.strip():
        raise RangeError("page range is empty")

    spans: list[PageSpan] = []
    parts = spec.split(",")
    for raw in parts:
        token = raw.strip()
        if not token:
            raise RangeError("page range has an empty part")
        spans.append(_parse_one(token))
    return spans


def resolve_page_ranges(spans: list[PageSpan], page_count: int) -> list[PageSpan]:
    """Replace ``end`` tokens and check bounds against *page_count*."""
    if page_count < 1:
        raise RangeError("document has no pages")

    resolved: list[PageSpan] = []
    for span in spans:
        start = _resolve_bound(span.start, page_count)
        end = _resolve_bound(span.end, page_count)
        if start > page_count:
            raise RangeError(
                f"page {start} is past the end of the document ({page_count} pages)"
            )
        if end > page_count:
            raise RangeError(
                f"page {end} is past the end of the document ({page_count} pages)"
            )
        if start > end:
            raise RangeError(f"page range start {start} comes after end {end}")
        resolved.append(PageSpan(start, end))
    return resolved


def _parse_one(token: str) -> PageSpan:
    if token.count("-") > 1:
        raise RangeError(f"{token!r} is not a valid page range")

    if "-" in token:
        left, right = token.split("-", 1)
        start = _parse_bound(left)
        end = _parse_bound(right)
        if isinstance(start, int) and isinstance(end, int) and start > end:
            raise RangeError(f"page range start {start} comes after end {end}")
        return PageSpan(start, end)

    bound = _parse_bound(token)
    return PageSpan(bound, bound)


def _parse_bound(token: str) -> PageBound:
    text = token.strip().lower()
    if not text:
        raise RangeError("page range has an empty bound")
    if text == "end":
        return "end"
    if not text.isdigit():
        raise RangeError(f"{token!r} is not a valid page number")
    value = int(text)
    if value < 1:
        raise RangeError("page numbers are 1-based")
    return value


def _resolve_bound(bound: PageBound, page_count: int) -> int:
    if bound == "end":
        return page_count
    return bound
