"""Find body headings and the block span to extract."""

from __future__ import annotations

from dataclasses import dataclass
import re

from docx.document import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from lxml.etree import _Element

from doctk.errors import DuplicateHeading, HeadingNotFound

_TOC_STYLE_PREFIXES = ("TOC", "Index")
_TOC_STYLE_NAMES = frozenset({"Table of Figures", "TOF", "Table of Authorities"})
_TOC_GALLERIES = frozenset(
    {"table of contents", "table of figures", "bibliography", "index"}
)


@dataclass(frozen=True)
class HeadingHit:
    text: str
    level: int
    style: str
    block_index: int


@dataclass(frozen=True)
class HeadingSpan:
    hit: HeadingHit
    elements: list[_Element]


def normalize_heading(text: str) -> str:
    return " ".join(text.split()).casefold()


def list_body_headings(document: Document) -> list[HeadingHit]:
    hits: list[HeadingHit] = []
    for index, element in enumerate(_body_blocks(document)):
        hit = _heading_in_block(document, element, index)
        if hit is not None:
            hits.append(hit)
    return hits


def find_heading_span(
    document: Document,
    title: str,
    nth: int | None = None,
) -> HeadingSpan:
    query = normalize_heading(title)
    if not query:
        raise HeadingNotFound("heading is empty")

    matches = [hit for hit in list_body_headings(document) if normalize_heading(hit.text) == query]
    if not matches:
        raise HeadingNotFound(f"no body heading named {title!r}")

    if nth is None:
        if len(matches) > 1:
            raise DuplicateHeading(
                f"heading {title!r} appears {len(matches)} times; pass --nth N to pick one"
            )
        chosen = matches[0]
    else:
        if nth < 1 or nth > len(matches):
            raise HeadingNotFound(
                f"heading {title!r} has {len(matches)} match(es); nth={nth} is out of range"
            )
        chosen = matches[nth - 1]

    blocks = _body_blocks(document)
    start = chosen.block_index
    end = len(blocks)
    for index in range(start + 1, len(blocks)):
        following = _heading_in_block(document, blocks[index], index)
        if following is not None and following.level <= chosen.level:
            end = index
            break
    return HeadingSpan(hit=chosen, elements=blocks[start:end])


def _body_blocks(document: Document) -> list[_Element]:
    return [
        child
        for child in document.element.body.iterchildren()
        if child.tag != qn("w:sectPr")
    ]


def _heading_in_block(
    document: Document, element: _Element, block_index: int
) -> HeadingHit | None:
    if element.tag != qn("w:p"):
        return None
    if _is_toc_or_index_paragraph(element):
        return None
    paragraph = Paragraph(element, document)
    level = _heading_level(paragraph)
    if level is None:
        return None
    text = paragraph.text.strip()
    if not text:
        return None
    style_name = paragraph.style.name if paragraph.style is not None else ""
    return HeadingHit(
        text=text, level=level, style=style_name, block_index=block_index
    )


def _heading_level(paragraph: Paragraph) -> int | None:
    style = paragraph.style
    if style is not None:
        name = style.name or ""
        if _is_skipped_style(name):
            return None
        match = re.fullmatch(r"Heading (\d+)", name)
        if match:
            return int(match.group(1)) - 1
    p_pr = paragraph._element.pPr
    if p_pr is not None:
        outline = p_pr.find(qn("w:outlineLvl"))
        if outline is not None:
            raw = outline.get(qn("w:val"))
            if raw is not None and raw.isdigit():
                return int(raw)
    return None


def _is_toc_or_index_paragraph(element: _Element) -> bool:
    if _paragraph_has_toc_field(element):
        return True
    # Style is checked via heading_level skip; also catch TOC styled paras
    # even when we only have the XML.
    p_pr = element.find(qn("w:pPr"))
    if p_pr is None:
        return False
    p_style = p_pr.find(qn("w:pStyle"))
    if p_style is None:
        return False
    val = p_style.get(qn("w:val")) or ""
    # Word stores style IDs like "TOC1", python-docx names like "TOC 1".
    compact = val.replace(" ", "")
    if compact.upper().startswith("TOC") or compact.upper().startswith("INDEX"):
        return True
    return False


def _is_skipped_style(name: str) -> bool:
    if name in _TOC_STYLE_NAMES:
        return True
    return any(name.startswith(prefix) for prefix in _TOC_STYLE_PREFIXES)


def _paragraph_has_toc_field(element: _Element) -> bool:
    texts = element.xpath(".//w:instrText/text()")
    joined = " ".join(texts)
    return bool(re.search(r"\bTOC\b", joined))


def is_toc_sdt(element: _Element) -> bool:
    if element.tag != qn("w:sdt"):
        return False
    galleries = element.xpath(".//w:docPartGallery/@w:val")
    for value in galleries:
        if value.lower() in _TOC_GALLERIES:
            return True
    instr = " ".join(element.xpath(".//w:instrText/text()"))
    return bool(re.search(r"\bTOC\b", instr))
