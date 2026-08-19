"""Command-line interface for doctk."""

from __future__ import annotations

from pathlib import Path

import typer

from doctk.errors import DoctkError, RangeError
from doctk.extract_heading import extract_by_heading

app = typer.Typer(
    name="doctk",
    help="Extract a slice of a Word document into a new Word document.",
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)


@app.callback()
def _root() -> None:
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
        _fail_runtime("page extract is not implemented yet")
    except RangeError as exc:
        _fail_usage(str(exc))
    except DoctkError as exc:
        _fail_runtime(str(exc))
