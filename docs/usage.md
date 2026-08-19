# doctk command reference

```text
doctk extract INPUT --pages RANGE -o OUTPUT
doctk extract INPUT --heading TITLE -o OUTPUT
doctk inspect INPUT
```

`-o` / `--output` is required for `extract`. doctk never overwrites the source file.

## Version

```text
doctk --version
doctk -V
```

Prints `doctk 0.1.0` (the value of `src/doctk/__init__.py`) and exits.

## extract

Write a new `.docx` containing only the slice.

Provide **exactly one** of `--pages` or `--heading`.

| Flag | Meaning |
|---|---|
| `INPUT` | Source `.docx` or `.doc`. Legacy `.doc` is converted through LibreOffice, then extracted. Output is always `.docx`. |
| `-o`, `--output` | Destination `.docx`. Required. |
| `-p`, `--pages` | 1-based page range as shown in Writer. Needs LibreOffice. |
| `-H`, `--heading` | Exact body heading title (case and extra spaces ignored). |
| `--nth N` | Which body match to use when the title repeats. 1-based. Only valid with `--heading`. |

### Page ranges

Same idea as PDFtk, 1-based, inclusive:

| Spec | Meaning |
|---|---|
| `1` | Page 1 |
| `1-5` | Pages 1 through 5 |
| `8-end` | Page 8 through the last page |
| `end` | The last page only |
| `1-3,8-10` | Two spans, concatenated in that order |

Spaces around commas are allowed: `1-3, 8-end`.

Errors such as `0`, `5-2`, or `1-3-5` fail before any output is written. A start page past the end of the document fails and reports the real page count.

### Headings

The title is matched after collapsing whitespace and ignoring case. `"Experiment 3"` matches `"  experiment   3 "`. It does not match `"Experiment 31"` or `"Experiment 3: Setup"`.

The slice starts at the matched heading and stops **before** the next heading of the same or higher level. Subheadings, tables, images, and lists stay in the slice.

Table of contents and index entries are not treated as the real heading. If the same title appears more than once in the body, doctk exits with an error unless you pass `--nth`.

## inspect

Prints:

- `Pages: N` from LibreOffice layout, or `Pages: unavailable (...)` if LibreOffice is missing
- Body headings with level (`H1`, `H2`, …), skipping TOC/index

Use this to see the exact heading text before `extract --heading`.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `2` | Usage or range-parse error |
| `1` | Runtime error (heading not found, LibreOffice missing for `--pages`, bad file) |

## Environment

| Variable | Meaning |
|---|---|
| `DOCTK_LIBREOFFICE` | Path to `soffice.exe` or to the LibreOffice `program` folder. Used when `soffice` is not on `PATH` and the default install location is not used. |

Discovery order:

1. `DOCTK_LIBREOFFICE`
2. `soffice` / `soffice.exe` on `PATH`
3. `%PROGRAMFILES%\LibreOffice\program`
4. `%PROGRAMFILES(X86)%\LibreOffice\program`
