"""Extract page ranges via LibreOffice layout."""

from __future__ import annotations

from pathlib import Path
import shutil
import tempfile

from doctk.compose import compose_documents
from doctk.errors import DoctkError
from doctk.libreoffice import LibreOfficeHelper
from doctk.ranges import parse_page_ranges, resolve_page_ranges


def extract_by_pages(
    source: str | Path,
    dest: str | Path,
    spec: str,
    *,
    helper: LibreOfficeHelper | None = None,
) -> None:
    source_path = Path(source)
    dest_path = Path(dest)
    if not source_path.is_file():
        raise DoctkError(f"file not found: {source_path}")
    if source_path.resolve() == dest_path.resolve():
        raise DoctkError("output path must not be the source document")

    spans = parse_page_ranges(spec)
    runner = helper or LibreOfficeHelper()

    tmpdir: Path | None = None
    try:
        work = source_path
        if source_path.suffix.lower() == ".doc":
            tmpdir = Path(tempfile.mkdtemp(prefix="doctk-"))
            converted = tmpdir / "converted.docx"
            runner.convert_to_docx(source_path, converted)
            work = converted

        page_count = runner.count_pages(work)
        resolved = resolve_page_ranges(spans, page_count)
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        if len(resolved) == 1:
            runner.extract_span(
                work, dest_path, int(resolved[0].start), int(resolved[0].end)
            )
            return

        if tmpdir is None:
            tmpdir = Path(tempfile.mkdtemp(prefix="doctk-"))
        parts: list[Path] = []
        for index, span in enumerate(resolved):
            part = tmpdir / f"span-{index}.docx"
            runner.extract_span(work, part, int(span.start), int(span.end))
            parts.append(part)
        compose_documents(parts, dest_path)
    except Exception:
        if dest_path.exists() and dest_path.resolve() != source_path.resolve():
            dest_path.unlink(missing_ok=True)
        raise
    finally:
        if tmpdir is not None:
            shutil.rmtree(tmpdir, ignore_errors=True)
