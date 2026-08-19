"""Errors raised by doctk."""


class DoctkError(Exception):
    """Base error for user-facing failures."""


class RangeError(DoctkError, ValueError):
    """A page-range string could not be parsed or resolved."""
