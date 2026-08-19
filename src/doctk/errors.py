"""Errors raised by doctk."""


class DoctkError(Exception):
    """Base error for user-facing failures."""


class RangeError(DoctkError, ValueError):
    """A page-range string could not be parsed or resolved."""


class HeadingError(DoctkError, ValueError):
    """A heading could not be found or was ambiguous."""


class HeadingNotFound(HeadingError):
    """No body heading matched the query."""


class DuplicateHeading(HeadingError):
    """More than one body heading matched and --nth was not given."""


class LibreOfficeNotFound(DoctkError):
    """LibreOffice is required for page operations but was not found."""
