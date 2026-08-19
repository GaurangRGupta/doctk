from pathlib import Path

import pytest
from docx import Document

from doctk.errors import DoctkError, RangeError
from doctk.extract_pages import extract_by_pages
from helpers import make_lab_manual


class FakeHelper:
    def __init__(self, page_count: int = 10) -> None:
        self.page_count = page_count
        self.calls: list[tuple] = []

    def count_pages(self, source: str | Path) -> int:
        self.calls.append(("count", Path(source)))
        return self.page_count

    def extract_span(
        self, source: str | Path, dest: str | Path, start: int, end: int
    ) -> None:
        self.calls.append(("extract", Path(source), Path(dest), start, end))
        doc = Document()
        doc.add_paragraph(f"pages {start}-{end}")
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        doc.save(dest)

    def convert_to_docx(self, source: str | Path, dest: str | Path) -> None:
        self.calls.append(("convert", Path(source), Path(dest)))
        shutil_copy_docx = Document()
        shutil_copy_docx.add_paragraph("converted")
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        shutil_copy_docx.save(dest)


def _src(tmp_path: Path) -> Path:
    path = tmp_path / "in.docx"
    make_lab_manual().save(path)
    return path


def test_single_range_calls_helper_once(tmp_path: Path):
    src = _src(tmp_path)
    dest = tmp_path / "out.docx"
    helper = FakeHelper(10)
    extract_by_pages(src, dest, "2-4", helper=helper)
    extracts = [c for c in helper.calls if c[0] == "extract"]
    assert len(extracts) == 1
    assert extracts[0][3:] == (2, 4)
    assert dest.is_file()
    assert Document(dest).paragraphs[0].text == "pages 2-4"


def test_end_token_uses_page_count(tmp_path: Path):
    src = _src(tmp_path)
    helper = FakeHelper(12)
    extract_by_pages(src, tmp_path / "out.docx", "8-end", helper=helper)
    extracts = [c for c in helper.calls if c[0] == "extract"]
    assert extracts[0][3:] == (8, 12)


def test_disjoint_ranges_extract_each_span(tmp_path: Path):
    src = _src(tmp_path)
    dest = tmp_path / "out.docx"
    helper = FakeHelper(10)
    extract_by_pages(src, dest, "1-3,8-9", helper=helper)
    extracts = [c for c in helper.calls if c[0] == "extract"]
    assert [c[3:] for c in extracts] == [(1, 3), (8, 9)]
    assert dest.is_file()
    texts = [p.text for p in Document(dest).paragraphs]
    assert "pages 1-3" in texts
    assert "pages 8-9" in texts


def test_out_of_range_uses_page_count(tmp_path: Path):
    src = _src(tmp_path)
    dest = tmp_path / "out.docx"
    helper = FakeHelper(10)
    with pytest.raises(RangeError, match="12"):
        extract_by_pages(src, dest, "12-end", helper=helper)
    assert not dest.exists()
    assert not any(c[0] == "extract" for c in helper.calls)


def test_invalid_range_before_helper(tmp_path: Path):
    src = _src(tmp_path)
    helper = FakeHelper(10)
    with pytest.raises(RangeError):
        extract_by_pages(src, tmp_path / "out.docx", "5-2", helper=helper)
    assert helper.calls == []


def test_refuses_to_overwrite_source(tmp_path: Path):
    src = _src(tmp_path)
    with pytest.raises(DoctkError, match="source"):
        extract_by_pages(src, src, "1", helper=FakeHelper(3))


def test_converts_doc_before_extract(tmp_path: Path):
    src = tmp_path / "legacy.doc"
    src.write_bytes(b"not-a-real-doc")
    dest = tmp_path / "out.docx"
    helper = FakeHelper(4)
    extract_by_pages(src, dest, "2", helper=helper)
    assert any(c[0] == "convert" for c in helper.calls)
    extracts = [c for c in helper.calls if c[0] == "extract"]
    assert extracts[0][3:] == (2, 2)
    assert extracts[0][1].suffix == ".docx"


@pytest.mark.libreoffice
def test_real_page_extract_keeps_middle_page(tmp_path: Path):
    from doctk.errors import LibreOfficeNotFound
    from doctk.libreoffice import find_libreoffice

    try:
        find_libreoffice()
    except LibreOfficeNotFound:
        pytest.skip("LibreOffice not installed")

    src = tmp_path / "three.docx"
    doc = Document()
    doc.add_paragraph("PAGEONE")
    doc.add_page_break()
    doc.add_paragraph("PAGETWO")
    doc.add_page_break()
    doc.add_paragraph("PAGETHREE")
    doc.save(src)

    dest = tmp_path / "page2.docx"
    extract_by_pages(src, dest, "2")
    joined = "\n".join(p.text for p in Document(dest).paragraphs)
    assert "PAGETWO" in joined
    assert "PAGEONE" not in joined
    assert "PAGETHREE" not in joined
