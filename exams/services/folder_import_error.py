"""Raised when one patient folder can't be imported. Only that folder fails."""


class FolderImportError(Exception):
    """
    FOLDER IMPORT ERROR ATTRIBUTES
    - stage: str - Step that failed: 'read', 'identify', 'merge' or 'save'
    - hint: str - What the user can do about it
    """

    def __init__(self, stage: str, message: str, hint: str = '') -> None:
        super().__init__(message)
        self.stage = stage
        self.hint = hint
