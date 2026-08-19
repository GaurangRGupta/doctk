from pathlib import Path

import pytest

from doctk.errors import LibreOfficeNotFound
from doctk.libreoffice import find_libreoffice, helper_script_path


def _fake_program(root: Path, *, python_name: str = "python.exe") -> Path:
    program = root / "program"
    program.mkdir(parents=True)
    (program / "soffice.exe").write_bytes(b"")
    (program / python_name).write_bytes(b"")
    return program


def test_env_var_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    program = _fake_program(tmp_path)
    monkeypatch.setenv("DOCTK_LIBREOFFICE", str(program))
    monkeypatch.setattr("doctk.libreoffice._which_soffice", lambda: None)
    monkeypatch.setattr("doctk.libreoffice._default_windows_candidates", lambda: [])
    found = find_libreoffice()
    assert found.program_dir == program
    assert found.soffice == program / "soffice.exe"
    assert found.python == program / "python.exe"


def test_env_var_soffice_exe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    program = _fake_program(tmp_path)
    monkeypatch.setenv("DOCTK_LIBREOFFICE", str(program / "soffice.exe"))
    monkeypatch.setattr("doctk.libreoffice._which_soffice", lambda: None)
    monkeypatch.setattr("doctk.libreoffice._default_windows_candidates", lambda: [])
    found = find_libreoffice()
    assert found.soffice == program / "soffice.exe"


def test_env_var_install_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    program = _fake_program(tmp_path / "LibreOffice")
    monkeypatch.setenv("DOCTK_LIBREOFFICE", str(tmp_path / "LibreOffice"))
    monkeypatch.setattr("doctk.libreoffice._which_soffice", lambda: None)
    monkeypatch.setattr("doctk.libreoffice._default_windows_candidates", lambda: [])
    found = find_libreoffice()
    assert found.program_dir == program


def test_missing_libreoffice(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.delenv("DOCTK_LIBREOFFICE", raising=False)
    monkeypatch.setattr("doctk.libreoffice._which_soffice", lambda: None)
    monkeypatch.setattr("doctk.libreoffice._default_windows_candidates", lambda: [])
    with pytest.raises(LibreOfficeNotFound, match="LibreOffice"):
        find_libreoffice()


def test_helper_sends_absolute_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from doctk.libreoffice import LibreOfficeHelper

    program = _fake_program(tmp_path)
    monkeypatch.setenv("DOCTK_LIBREOFFICE", str(program))
    monkeypatch.setattr("doctk.libreoffice._which_soffice", lambda: None)
    monkeypatch.setattr("doctk.libreoffice._default_windows_candidates", lambda: [])

    captured: dict[str, list[str]] = {}

    def fake_run(command, **kwargs):
        captured["command"] = list(command)

        class Result:
            returncode = 0
            stdout = '{"ok": true, "pages": 3}'
            stderr = ""

        return Result()

    monkeypatch.setattr("doctk.libreoffice.subprocess.run", fake_run)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "doc.docx").write_bytes(b"x")

    pages = LibreOfficeHelper().count_pages("doc.docx")
    assert pages == 3
    args = captured["command"]
    input_path = Path(args[args.index("--input") + 1])
    assert input_path.is_absolute()
    assert input_path.name == "doc.docx"


def test_helper_path_uses_package_file_when_not_frozen():
    path = helper_script_path()
    assert path.name == "lo_helper.py"
    assert path.is_file()


def test_helper_path_uses_meipass_when_frozen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    bundled = tmp_path / "lo_helper.py"
    bundled.write_text("# frozen helper\n", encoding="utf-8")
    monkeypatch.setattr("doctk.libreoffice.sys.frozen", True, raising=False)
    monkeypatch.setattr("doctk.libreoffice.sys._MEIPASS", str(tmp_path), raising=False)
    assert helper_script_path() == bundled
