from pathlib import Path

from docx import Document
from typer.testing import CliRunner

from doctk.cli import app
from helpers import make_lab_manual

runner = CliRunner()


def _lab(tmp_path: Path) -> Path:
    path = tmp_path / "lab.docx"
    make_lab_manual(with_image=True).save(path)
    return path


def test_extract_help_names_both_modes():
    result = runner.invoke(app, ["extract", "--help"])
    assert result.exit_code == 0
    text = result.stdout
    assert "--pages" in text
    assert "--heading" in text
    assert "--output" in text


def test_extract_heading_writes_slice(tmp_path: Path):
    src = _lab(tmp_path)
    dest = tmp_path / "exp3.docx"
    result = runner.invoke(
        app,
        ["extract", str(src), "--heading", "Experiment 3", "-o", str(dest)],
    )
    assert result.exit_code == 0, result.stdout + result.stderr
    assert dest.is_file()
    texts = [p.text for p in Document(dest).paragraphs]
    assert "Experiment 3" in texts
    assert "Experiment 4" not in texts


def test_extract_heading_nth(tmp_path: Path):
    src = tmp_path / "dup.docx"
    make_lab_manual(duplicate_experiment_3=True).save(src)
    dest = tmp_path / "second.docx"
    result = runner.invoke(
        app,
        [
            "extract",
            str(src),
            "--heading",
            "Experiment 3",
            "--nth",
            "2",
            "-o",
            str(dest),
        ],
    )
    assert result.exit_code == 0, result.stdout + result.stderr
    texts = [p.text for p in Document(dest).paragraphs]
    assert "A second write-up." in texts
    assert "Beaker and flask." not in texts


def test_missing_output_is_usage_error(tmp_path: Path):
    src = _lab(tmp_path)
    result = runner.invoke(app, ["extract", str(src), "--heading", "Experiment 3"])
    assert result.exit_code == 2


def test_pages_and_heading_together_is_usage_error(tmp_path: Path):
    src = _lab(tmp_path)
    result = runner.invoke(
        app,
        [
            "extract",
            str(src),
            "--pages",
            "1-2",
            "--heading",
            "Experiment 3",
            "-o",
            str(tmp_path / "out.docx"),
        ],
    )
    assert result.exit_code == 2
    assert "--pages" in result.stdout or "--pages" in result.stderr
    assert "--heading" in result.stdout or "--heading" in result.stderr


def test_neither_mode_is_usage_error(tmp_path: Path):
    src = _lab(tmp_path)
    result = runner.invoke(
        app, ["extract", str(src), "-o", str(tmp_path / "out.docx")]
    )
    assert result.exit_code == 2


def test_missing_heading_exits_1(tmp_path: Path):
    src = _lab(tmp_path)
    dest = tmp_path / "missing.docx"
    result = runner.invoke(
        app,
        ["extract", str(src), "--heading", "Appendix", "-o", str(dest)],
    )
    assert result.exit_code == 1
    assert "Appendix" in result.stdout or "Appendix" in result.stderr
    assert not dest.exists()
