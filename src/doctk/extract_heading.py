"""Extract a heading section into a new Word document."""

from __future__ import annotations

from pathlib import Path
import shutil

from docx import Document
from docx.oxml.ns import qn
from lxml.etree import _Element

from doctk.errors import DoctkError
from doctk.headings import HeadingHit, find_heading_span


def extract_by_heading(
    source: str | Path,
    dest: str | Path,
    title: str,
    nth: int | None = None,
) -> HeadingHit:
    """Copy *source* to *dest* keeping only the named heading section."""
    source_path = Path(source)
    dest_path = Path(dest)
    if not source_path.is_file():
        raise DoctkError(f"file not found: {source_path}")
    if source_path.resolve() == dest_path.resolve():
        raise DoctkError("output path must not be the source document")

    source_doc = Document(str(source_path))
    find_heading_span(source_doc, title, nth=nth)

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, dest_path)
    try:
        out = Document(str(dest_path))
        span = find_heading_span(out, title, nth=nth)
        _keep_only(out, span.elements)
        out.save(str(dest_path))
    except Exception:
        dest_path.unlink(missing_ok=True)
        raise
    return span.hit


def _keep_only(document: Document, keep: list[_Element]) -> None:
    keep_ids = {id(element) for element in keep}
    body = document.element.body
    for child in list(body):
        if child.tag == qn("w:sectPr"):
            continue
        if id(child) not in keep_ids:
            body.remove(child)
