"""Interface every text-extraction strategy implements."""


import logging
from abc import ABC, abstractmethod
from typing import Any, Dict



logger = logging.getLogger(__name__)


class ExtractorStrategy(ABC):
    """Abstract base class for text extraction strategies."""

    @abstractmethod
    def extract(self, file_content: bytes) -> Dict[str, Any]:
        """
        Extract data from file content.

        Args:
            file_content: Raw file bytes

        Returns:
            Dict with keys: id, name, last_name, birthdate, exam_date, gender
        """
        pass
