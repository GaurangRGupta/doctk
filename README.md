# doctk

Extract a slice of a Word document into a new Word document.

Use it like PDFtk: pull out the pages you see in Writer, or pull out a named heading section such as `Experiment 3`, and write a new `.docx`.

## Requirements

- Windows 10 or 11 for the winget / release binary
- [LibreOffice](https://www.libreoffice.org/) for `--pages` and for the page count in `inspect` (heading extract does not need it)
- Developers: Python 3.11+ and [uv](https://docs.astral.sh/uv/)

## Install

### Windows (winget)

```powershell
winget install GaurangRGupta.doctk
doctk --version
```

The first listing has to be accepted into the [winget community repo](https://github.com/microsoft/winget-pkgs). Until that PR is merged, download the `.exe` from [Releases](https://github.com/GaurangRGupta/doctk/releases).

### From this repo (developers)

```powershell
.\scripts\install.ps1
```

That creates the project virtualenv, installs dev tools, and puts `doctk` on your PATH via `uv tool install`.

If the command is not found after install, add `%USERPROFILE%\.local\bin` to PATH, or run:

```powershell
uv tool update-shell
```

Then open a new terminal.

Manual install:

```powershell
uv sync --extra dev
uv tool install --editable .
```

## Examples

```powershell
# See page count and real body headings (skips the table of contents)
doctk inspect lab.docx

# Pages as they appear in Writer
doctk extract lab.docx --pages 1-5 -o intro.docx
doctk extract lab.docx --pages 1-3,8-end -o excerpt.docx

# A named section: from that heading until the next same-level heading
doctk extract lab.docx --heading "Experiment 3" -o exp3.docx
```

Heading extract ignores TOC/index lines that happen to say the same title. If the title appears twice in the body, pass `--nth 2`.

## Develop

```powershell
uv sync --extra dev
uv run pytest
uv run doctk --help
```

The LibreOffice integration test is marked and skipped when Writer is not installed:

```powershell
uv run pytest -m libreoffice
```

## More

- [Command reference](docs/usage.md)
- [How slicing works](docs/slicing.md)
- [Releasing to GitHub and winget](docs/release.md)
