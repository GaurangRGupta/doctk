"""Builders for in-memory Word fixtures used by tests."""

from __future__ import annotations

import base64
from io import BytesIO

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches

# 1x1 PNG
PNG_1x1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _ensure_style(doc: Document, name: str) -> None:
    names = {style.name for style in doc.styles}
    if name not in names:
        doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)


def _sdt_toc(paragraph_texts: list[str]) -> OxmlElement:
    sdt = OxmlElement("w:sdt")
    sdt_pr = OxmlElement("w:sdtPr")
    doc_part = OxmlElement("w:docPartObj")
    gallery = OxmlElement("w:docPartGallery")
    gallery.set(qn("w:val"), "Table of Contents")
    doc_part.append(gallery)
    doc_part.append(OxmlElement("w:docPartUnique"))
    sdt_pr.append(doc_part)
    sdt.append(sdt_pr)

    content = OxmlElement("w:sdtContent")
    for text in paragraph_texts:
        paragraph = OxmlElement("w:p")
        run = OxmlElement("w:r")
        t = OxmlElement("w:t")
        t.text = text
        run.append(t)
        paragraph.append(run)
        content.append(paragraph)
    sdt.append(content)
    return sdt


def make_lab_manual(
    *, duplicate_experiment_3: bool = False, with_image: bool = False
) -> Document:
    """Lab-manual shaped document: TOC + Experiment 1–4.

    The TOC lists ``Experiment 3`` both as a TOC-1 paragraph and inside a
    TOC content control so extract-by-heading must ignore those.
    """
    doc = Document()
    _ensure_style(doc, "TOC 1")
    _ensure_style(doc, "Index 1")

    doc.add_paragraph("Contents")
    toc_line = doc.add_paragraph("Experiment 3")
    toc_line.style = "TOC 1"

    index_line = doc.add_paragraph("Experiment 3")
    index_line.style = "Index 1"

    doc.element.body.append(
        _sdt_toc(["Experiment 3", "Experiment 4"])
    )

    doc.add_heading("Experiment 1", level=1)
    doc.add_paragraph("Intro one.")

    doc.add_heading("Experiment 2", level=1)
    doc.add_paragraph("Intro two.")

    doc.add_heading("Experiment 3", level=1)
    doc.add_heading("Materials", level=2)
    doc.add_paragraph("Beaker and flask.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Item"
    table.cell(0, 1).text = "Qty"
    table.cell(1, 0).text = "Beaker"
    table.cell(1, 1).text = "1"
    doc.add_paragraph("Procedure text.")
    if with_image:
        doc.add_picture(BytesIO(PNG_1x1), width=Inches(0.3))

    if duplicate_experiment_3:
        doc.add_heading("Experiment 3", level=1)
        doc.add_paragraph("A second write-up.")

    doc.add_heading("Experiment 4", level=1)
    doc.add_paragraph("Intro four.")
    return doc
