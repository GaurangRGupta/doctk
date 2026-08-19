"""LibreOffice helper. Run with LibreOffice's python.exe, not the project venv.

Commands:
  count   --input FILE
  extract --input FILE --output FILE --start N --end N
  convert --input FILE --output FILE

Stdout is a single JSON object. This file must not import doctk.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    try:
        payload = _dispatch(args)
        sys.stdout.write(json.dumps(payload) + "\n")
        return 0 if payload.get("ok") else 1
    except Exception as exc:
        sys.stdout.write(json.dumps({"ok": False, "error": str(exc)}) + "\n")
        return 1


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="lo_helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    count = sub.add_parser("count")
    count.add_argument("--input", required=True)

    extract = sub.add_parser("extract")
    extract.add_argument("--input", required=True)
    extract.add_argument("--output", required=True)
    extract.add_argument("--start", type=int, required=True)
    extract.add_argument("--end", type=int, required=True)

    convert = sub.add_parser("convert")
    convert.add_argument("--input", required=True)
    convert.add_argument("--output", required=True)

    return parser.parse_args(argv)


def _dispatch(args: argparse.Namespace) -> dict:
    with _Office() as office:
        if args.cmd == "count":
            doc = office.load(args.input)
            try:
                return {"ok": True, "pages": office.page_count(doc)}
            finally:
                doc.close(True)
        if args.cmd == "convert":
            doc = office.load(args.input)
            try:
                office.save_docx(doc, args.output)
                return {"ok": True}
            finally:
                doc.close(True)
        if args.cmd == "extract":
            if args.start < 1 or args.end < args.start:
                return {
                    "ok": False,
                    "error": f"invalid page span {args.start}-{args.end}",
                }
            doc = office.load(args.input)
            try:
                pages = office.page_count(doc)
                if args.start > pages:
                    return {
                        "ok": False,
                        "error": (
                            f"page {args.start} is past the end of the document "
                            f"({pages} pages)"
                        ),
                    }
                end = min(args.end, pages)
                office.trim_pages(doc, args.start, end, pages)
                office.save_docx(doc, args.output)
                return {"ok": True, "pages": pages}
            finally:
                doc.close(True)
    return {"ok": False, "error": "unknown command"}


class _Office:
    def __init__(self) -> None:
        self.program_dir = os.path.dirname(os.path.abspath(sys.executable))
        self.pipe_name = "doctk_" + uuid.uuid4().hex[:12]
        self.profile_dir = tempfile.mkdtemp(prefix="doctk-lo-")
        self.proc: subprocess.Popen | None = None
        self.desktop = None

    def __enter__(self) -> "_Office":
        self.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()

    def start(self) -> None:
        import uno
        from com.sun.star.connection import NoConnectException

        soffice = _soffice_path(self.program_dir)
        profile_url = _file_url(self.profile_dir)
        command = [
            soffice,
            "--headless",
            "--nologo",
            "--nofirststartwizard",
            "--norestore",
            "--nodefault",
            "--nolockcheck",
            f"-env:UserInstallation={profile_url}",
            f"--accept=pipe,name={self.pipe_name};urp;StarOffice.ComponentContext",
        ]
        self.proc = subprocess.Popen(
            command,
            cwd=self.program_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ctx = uno.getComponentContext()
        resolver = ctx.ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", ctx
        )
        url = f"uno:pipe,name={self.pipe_name};urp;StarOffice.ComponentContext"
        deadline = time.time() + 60
        last_error: Exception | None = None
        remote = None
        while time.time() < deadline:
            try:
                remote = resolver.resolve(url)
                break
            except NoConnectException as exc:
                last_error = exc
                if self.proc.poll() is not None:
                    raise RuntimeError(
                        "LibreOffice exited before a connection was accepted"
                    ) from exc
                time.sleep(0.2)
        if remote is None:
            raise RuntimeError(f"could not connect to LibreOffice: {last_error}")
        self.desktop = remote.ServiceManager.createInstanceWithContext(
            "com.sun.star.frame.Desktop", remote
        )

    def stop(self) -> None:
        try:
            if self.desktop is not None:
                self.desktop.terminate()
        except Exception:
            pass
        if self.proc is not None and self.proc.poll() is None:
            try:
                self.proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        shutil.rmtree(self.profile_dir, ignore_errors=True)

    def load(self, path: str):
        import uno

        url = uno.systemPathToFileUrl(os.path.abspath(path))
        doc = self.desktop.loadComponentFromURL(
            url, "_blank", 0, _props(Hidden=True, ReadOnly=False)
        )
        if doc is None:
            raise RuntimeError(f"LibreOffice could not open {path}")
        return doc

    def save_docx(self, doc, path: str) -> None:
        import uno

        dest = os.path.abspath(path)
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        url = uno.systemPathToFileUrl(dest)
        doc.storeToURL(
            url,
            _props(FilterName="MS Word 2007 XML", Overwrite=True),
        )

    def page_count(self, doc) -> int:
        cursor = doc.getCurrentController().getViewCursor()
        cursor.gotoEnd(False)
        pages = int(cursor.getPage())
        return max(pages, 1)

    def trim_pages(self, doc, start: int, end: int, page_count: int) -> None:
        cursor = doc.getCurrentController().getViewCursor()
        if end < page_count:
            cursor.jumpToPage(end)
            cursor.jumpToEndOfPage()
            cursor.gotoEnd(True)
            cursor.setString("")
        if start > 1:
            cursor.gotoStart(False)
            cursor.jumpToPage(start)
            cursor.jumpToStartOfPage()
            if cursor.goLeft(1, False):
                cursor.gotoStart(True)
                cursor.setString("")


def _soffice_path(program_dir: str) -> str:
    for name in ("soffice.exe", "soffice.com", "soffice"):
        path = os.path.join(program_dir, name)
        if os.path.isfile(path):
            return path
    raise RuntimeError(f"soffice not found in {program_dir}")


def _file_url(path: str) -> str:
    abs_path = os.path.abspath(path).replace("\\", "/")
    if not abs_path.startswith("/"):
        abs_path = "/" + abs_path
    return "file://" + abs_path


def _props(**values):
    from com.sun.star.beans import PropertyValue

    items = []
    for name, value in values.items():
        item = PropertyValue()
        item.Name = name
        item.Value = value
        items.append(item)
    return tuple(items)


if __name__ == "__main__":
    sys.exit(main())
