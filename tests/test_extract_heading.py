from pathlib import Path

import pytest
from docx import Document

from doctk.errors import DoctkError, HeadingNotFound
from doctk.extract_heading import extract_by_heading
from helpers import make_lab_manual


def _save(doc: Document, path: Path) -> Path:
    doc.save(path)
    return path


def test_extract_writes_experiment_only(tmp_path: Path):
    src = _save(make_lab_manual(with_image=True), tmp_path / "lab.docx")
    dest = tmp_path / "exp3.docx"

    hit = extract_by_heading(src, dest, "Experiment 3")

    assert dest.is_file()
    assert hit.text == "Experiment 3"
    out = Document(dest)
    texts = [p.text for p in out.paragraphs]
    assert texts[0] == "Experiment 3"
    assert "Materials" in texts
    assert "Beaker and flask." in texts
    assert "Procedure text." in texts
    assert "Experiment 4" not in texts
    assert "Intro four." not in texts
    assert "Intro two." not in texts
    assert "Contents" not in texts
    assert all(p.text != "Experiment 3" or i == 0 for i, p in enumerate(out.paragraphs))
    assert len(out.tables) == 1
    assert out.tables[0].cell(1, 0).text == "Beaker"
    assert len(out.inline_shapes) == 1


def test_extract_does_not_modify_source(tmp_path: Path):
    src = _save(make_lab_manual(), tmp_path / "lab.docx")
    before = Document(src)
    before_count = len(before.paragraphs)
    extract_by_heading(src, tmp_path / "out.docx", "Experiment 1")
    after = Document(src)
    assert len(after.paragraphs) == before_count
    assert after.paragraphs[0].text == before.paragraphs[0].text


def test_refuses_to_overwrite_source(tmp_path: Path):
    src = _save(make_lab_manual(), tmp_path / "lab.docx")
    with pytest.raises(DoctkError, match="source"):
        extract_by_heading(src, src, "Experiment 3")


def test_missing_heading_does_not_create_output(tmp_path: Path):
    src = _save(make_lab_manual(), tmp_path / "lab.docx")
    dest = tmp_path / "missing.docx"
    with pytest.raises(HeadingNotFound):
        extract_by_heading(src, dest, "Appendix")
    assert not dest.exists()
