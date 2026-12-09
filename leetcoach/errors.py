"""Exceptions shown to the user as a one-line error instead of a traceback."""


class LeetCoachError(Exception):
    """Base class for expected, user-facing errors."""


class CatalogError(LeetCoachError):
    """The bundled problem catalog is malformed."""


class UnknownProblemError(LeetCoachError):
    """A slug that is not in the catalog."""


class ProgressError(LeetCoachError):
    """progress.json is missing required data or is malformed."""
