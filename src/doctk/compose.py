"""Concatenate Word documents while keeping styles."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docxcompose.composer import Composer


def compose_documents(paths: list[str | Path], dest: str | Path) -> None:
    if not paths:
        raise ValueError("compose_documents requires at least one document")
    master = Document(str(paths[0]))
    composer = Composer(master)
    for path in paths[1:]:
        composer.append(Document(str(path)))
    composer.save(str(dest))
