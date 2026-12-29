"""Interface every text-extraction strategy implements."""

from abc import ABC, abstractmethod
from typing import Any


class ExtractorStrategy(ABC):
    """Abstract base class for text extraction strategies."""

    @abstractmethod
    def extract(self, file_content: bytes, filename: str = '') -> dict[str, Any]:
        """
        Extract patient and exam data from a PDF. Raises if it cannot be read.

        Returns a dict with id, name, last_name, gender ('' when not found), birthdate,
        exam_date (None when not found) and warnings (list of messages for the user).
        """
