"""Locate LibreOffice and run the page-extract helper with its Python."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from doctk.errors import DoctkError, LibreOfficeNotFound

_ENV_VAR = "DOCTK_LIBREOFFICE"
_HELPER_NAME = "lo_helper.py"


def helper_script_path() -> Path:
    """Path to lo_helper.py for LibreOffice's Python.

    When frozen by PyInstaller the file is unpacked under ``sys._MEIPASS``.
    """
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            bundled = Path(meipass) / _HELPER_NAME
            if bundled.is_file():
                return bundled
    return Path(__file__).with_name(_HELPER_NAME)


@dataclass(frozen=True)
class LibreOffice:
    program_dir: Path
    soffice: Path
    python: Path


def find_libreoffice() -> LibreOffice:
    """Find a LibreOffice program directory with soffice and Python."""
    env = os.environ.get(_ENV_VAR)
    if env:
        found = _from_hint(Path(env))
        if found is None:
            raise LibreOfficeNotFound(
                f"{_ENV_VAR} is set to {env!r} but soffice was not found there"
            )
        return found

    which = _which_soffice()
    if which is not None:
        found = _from_hint(which)
        if found is not None:
            return found

    for candidate in _default_windows_candidates():
        found = _from_hint(candidate)
        if found is not None:
            return found

    raise LibreOfficeNotFound(
        "LibreOffice was not found. Install LibreOffice or set "
        f"{_ENV_VAR} to the program folder (the one that contains soffice)."
    )


def _which_soffice() -> Path | None:
    for name in ("soffice", "soffice.exe"):
        hit = shutil.which(name)
        if hit:
            return Path(hit)
    return None


def _default_windows_candidates() -> list[Path]:
    if sys.platform != "win32":
        return []
    roots = [
        os.environ.get("PROGRAMFILES", r"C:\Program Files"),
        os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
    ]
    return [Path(root) / "LibreOffice" / "program" for root in roots if root]


def _from_hint(hint: Path) -> LibreOffice | None:
    hint = hint.expanduser()
    search = [hint]
    if hint.name.lower() in {"soffice", "soffice.exe"}:
        search.append(hint.parent)
        search.append(hint.parent.parent / "program")
    else:
        search.append(hint / "program")
        search.append(hint / "LibreOffice" / "program")

    for directory in search:
        soffice = _first_existing(directory, "soffice.exe", "soffice")
        if soffice is None:
            continue
        program = soffice.parent
        python = _first_existing(program, "python.exe", "python")
        if python is None:
            continue
        return LibreOffice(program_dir=program, soffice=soffice, python=python)
    return None


def _absolute(path: str | Path) -> str:
    """Resolve paths before handing them to the helper.

    The helper process starts with cwd set to LibreOffice's program
    directory, so a relative path would be looked up there.
    """
    return str(Path(path).expanduser().resolve())


def _first_existing(directory: Path, *names: str) -> Path | None:
    for name in names:
        path = directory / name
        if path.is_file():
            return path
    return None


class LibreOfficeHelper:
    """Run lo_helper.py with LibreOffice's bundled Python."""

    def count_pages(self, source: str | Path) -> int:
        payload = self._run(["count", "--input", _absolute(source)])
        return int(payload["pages"])

    def extract_span(
        self,
        source: str | Path,
        dest: str | Path,
        start: int,
        end: int,
    ) -> None:
        self._run(
            [
                "extract",
                "--input",
                _absolute(source),
                "--output",
                _absolute(dest),
                "--start",
                str(start),
                "--end",
                str(end),
            ]
        )

    def convert_to_docx(self, source: str | Path, dest: str | Path) -> None:
        self._run(
            [
                "convert",
                "--input",
                _absolute(source),
                "--output",
                _absolute(dest),
            ]
        )

    def _run(self, args: list[str]) -> dict:
        lo = find_libreoffice()
        command = [str(lo.python), str(helper_script_path()), *args]
        env = os.environ.copy()
        env["PATH"] = str(lo.program_dir) + os.pathsep + env.get("PATH", "")
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
                cwd=str(lo.program_dir),
                env=env,
            )
        except OSError as exc:
            raise DoctkError(f"failed to start LibreOffice Python: {exc}") from exc
        if result.returncode != 0:
            message = (result.stderr or result.stdout or "LibreOffice helper failed").strip()
            raise DoctkError(message)
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise DoctkError(
                "LibreOffice helper returned invalid JSON: "
                + (result.stdout or result.stderr or str(exc))
            ) from exc
        if not payload.get("ok", False):
            raise DoctkError(payload.get("error") or "LibreOffice helper failed")
        return payload
