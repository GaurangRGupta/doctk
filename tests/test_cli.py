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


def test_version_long_option():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "doctk 0.1.0"


def test_version_short_option():
    result = runner.invoke(app, ["-V"])
    assert result.exit_code == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "doctk 0.1.0"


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


def test_extract_pages_uses_page_extractor(tmp_path: Path, monkeypatch):
    src = _lab(tmp_path)
    dest = tmp_path / "out.docx"
    seen: dict[str, object] = {}

    def fake(source, dest_path, spec, helper=None):
        seen["spec"] = spec
        seen["source"] = str(source)
        Document().save(dest_path)

    monkeypatch.setattr("doctk.cli.extract_by_pages", fake)
    result = runner.invoke(
        app,
        ["extract", str(src), "--pages", "2-4", "-o", str(dest)],
    )
    assert result.exit_code == 0, result.stdout + result.stderr
    assert seen["spec"] == "2-4"
    assert dest.is_file()


def test_invalid_page_range_is_usage_error(tmp_path: Path):
    src = _lab(tmp_path)
    result = runner.invoke(
        app,
        ["extract", str(src), "--pages", "5-2", "-o", str(tmp_path / "out.docx")],
    )
    assert result.exit_code == 2
    assert "start" in (result.stdout + result.stderr).lower()


def test_inspect_lists_body_headings(tmp_path: Path, monkeypatch):
    src = _lab(tmp_path)

    class FakeHelper:
        def count_pages(self, source):
            return 12

    monkeypatch.setattr("doctk.cli.LibreOfficeHelper", FakeHelper)
    result = runner.invoke(app, ["inspect", str(src)])
    assert result.exit_code == 0, result.stdout + result.stderr
    assert "Pages: 12" in result.stdout
    assert "Experiment 3" in result.stdout
    assert "Materials" in result.stdout
    # TOC decoy should not be listed twice / as a heading row only from body
    assert result.stdout.count("Experiment 3") == 1


def test_inspect_without_libreoffice_still_lists_headings(
    tmp_path: Path, monkeypatch
):
    from doctk.errors import LibreOfficeNotFound

    src = _lab(tmp_path)

    class FakeHelper:
        def count_pages(self, source):
            raise LibreOfficeNotFound("LibreOffice was not found")

    monkeypatch.setattr("doctk.cli.LibreOfficeHelper", FakeHelper)
    result = runner.invoke(app, ["inspect", str(src)])
    assert result.exit_code == 0, result.stdout + result.stderr
    assert "Pages: unavailable" in result.stdout
    assert "Experiment 3" in result.stdout
