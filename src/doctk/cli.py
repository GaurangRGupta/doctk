import typer

app = typer.Typer(
    name="doctk",
    help="Extract a slice of a Word document into a new Word document.",
    no_args_is_help=True,
)
