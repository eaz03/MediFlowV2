"""Raised when the programming sheet as a whole can't be used (not for single bad rows)."""


class ProgrammingSheetError(Exception):
    """The file is unreadable or has no recognizable header. `hint` says what the user can do."""

    def __init__(self, message: str, hint: str = '') -> None:
        super().__init__(message)
        self.hint = hint
