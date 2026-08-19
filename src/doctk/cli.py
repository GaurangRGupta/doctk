"""Command-line interface for doctk."""

from __future__ import annotations

from pathlib import Path

import typer

from docx import Document

from doctk import __version__
from doctk.errors import DoctkError, LibreOfficeNotFound, RangeError
from doctk.extract_heading import extract_by_heading
from doctk.extract_pages import extract_by_pages
from doctk.headings import list_body_headings
from doctk.libreoffice import LibreOfficeHelper

app = typer.Typer(
    name="doctk",
    help="Extract a slice of a Word document into a new Word document.",
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"doctk {__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        help="Show the version and exit.",
        callback=_show_version,
        is_eager=True,
    ),
) -> None:
    """Extract a slice of a Word document into a new Word document."""


def _fail_usage(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(code=2)


def _fail_runtime(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(code=1)


@app.command()
def extract(
    input_file: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="Source Word document (.docx or .doc).",
        show_default=False,
    ),
    output: Path = typer.Option(
        ...,
        "--output",
        "-o",
        help="New Word file to write. Required; never overwrites the source.",
        show_default=False,
    ),
    pages: str | None = typer.Option(
        None,
        "--pages",
        "-p",
        help='Page range as shown in Writer, e.g. "1-5" or "1-3,8-end".',
    ),
    heading: str | None = typer.Option(
        None,
        "--heading",
        "-H",
        help='Body heading title to extract, e.g. "Experiment 3".',
    ),
    nth: int | None = typer.Option(
        None,
        "--nth",
        min=1,
        help="Which match to use when the same heading appears more than once.",
    ),
) -> None:
    """Write a new Word file containing only a page range or a heading section."""
    if pages and heading:
        _fail_usage("Use either --pages or --heading, not both.")
    if not pages and not heading:
        _fail_usage("Provide --pages or --heading.")
    if nth is not None and heading is None:
        _fail_usage("--nth is only used with --heading.")

    try:
        if heading is not None:
            extract_by_heading(input_file, output, heading, nth=nth)
            typer.echo(f"Wrote {output}")
            return
        extract_by_pages(input_file, output, pages)
        typer.echo(f"Wrote {output}")
    except RangeError as exc:
        _fail_usage(str(exc))
    except DoctkError as exc:
        _fail_runtime(str(exc))


@app.command()
def inspect(
    input_file: Path = typer.Argument(
        ...,
        exists=True,
        dir_okay=False,
        readable=True,
        help="Word document to inspect.",
        show_default=False,
    ),
) -> None:
    """Show page count and body headings (skips the table of contents)."""
    try:
        document = Document(str(input_file))
    except Exception as exc:
        _fail_runtime(f"could not open {input_file}: {exc}")

    try:
        pages = LibreOfficeHelper().count_pages(input_file)
        typer.echo(f"Pages: {pages}")
    except (LibreOfficeNotFound, DoctkError) as exc:
        typer.echo(f"Pages: unavailable ({exc})")

    headings = list_body_headings(document)
    typer.echo("Headings:")
    if not headings:
        typer.echo("  (none)")
        return
    for hit in headings:
        typer.echo(f"  H{hit.level + 1}  {hit.text}")
