"""Entry point for extraction: delegates to a strategy (dependency inversion)."""


import logging
from typing import Any, Dict

from django.core.files.uploadedfile import UploadedFile

from exams.services.extractor_strategy import ExtractorStrategy
from exams.services.regex_text_extractor import RegexTextExtractor

logger = logging.getLogger(__name__)


class TextExtractor:
    """
    Main text extractor - delegates to specific strategies.
    Can be easily extended with new strategies (OCR, ML, etc.)
    """

    def __init__(self, strategy: ExtractorStrategy = None):
        """
        Initialize with extraction strategy.
        Defaults to regex-based extraction.
        """
        self.strategy = strategy or RegexTextExtractor()

    def extract(self, uploaded_file: UploadedFile) -> Dict[str, Any]:
        """
        Extract text from uploaded file.
        
        Args:
            uploaded_file: Django UploadedFile object
            
        Returns:
            Dict with extracted data
        """
        try:
            file_content = uploaded_file.read()
            uploaded_file.seek(0)  # Reset file pointer for potential re-reads
            return self.strategy.extract(file_content, uploaded_file.name)
        except Exception as e:
            logger.error(f"Text extraction failed: {str(e)}", exc_info=True)
            return self._empty_result()

    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result on failure."""
        return {
            'id': '',
            'name': '',
            'last_name': '',
            'birthdate': None,
            'exam_date': None,
            'gender': '',
            'warnings': [],
        }
