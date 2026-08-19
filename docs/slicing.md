# How slicing works

Word files do not store a list of pages. Pages exist only after a layout engine draws the document. Headings *are* stored in the file.

## Pages (`--pages`)

doctk opens the document in LibreOffice Writer (headless), reads the page count from the laid-out view, and deletes everything outside the requested range. The remaining document is saved as `.docx`.

That keeps styles, images, tables, headers, footers, footnotes, and numbering, because it is the original document with content trimmed — not a PDF round-trip.

Disjoint ranges such as `1-3,8-9` are extracted one span at a time and then concatenated.

LibreOffice is required. Project Python never imports UNO; a helper script runs under LibreOffice’s own `python.exe`. Set `DOCTK_LIBREOFFICE` if Writer is installed somewhere unusual.

A leftover empty paragraph from a page break is possible at the edge of a slice.

## Headings (`--heading`)

doctk walks the document body in order (paragraphs, tables, content controls). It does **not** use `Document.paragraphs` alone, which would drop tables and scramble order.

These are ignored when matching a title:

- Table of Contents content controls (`docPartGallery` = Table of Contents)
- Paragraphs styled `TOC 1`…`TOC 9`, `TOC Heading`
- `Index 1`…`Index 9`, Table of Figures
- Fields whose instruction is `TOC`

The first remaining heading whose normalized text equals the query is the start. Extraction continues until the next heading whose outline level is less than or equal to the start (Heading 1 stops at the next Heading 1; Heading 2 stops at the next Heading 1 or 2).

Implementation: copy the source file, delete body blocks outside the span, save. Styles, images, headers, and numbering stay with the file.

## What is out of scope

- Merge, burst, stamp, or encrypt as user-facing commands
- Page extract without LibreOffice
- Editing text, comments, or tracked changes
