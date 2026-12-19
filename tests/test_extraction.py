"""
Both text extractors read the fake exam PDFs correctly.

There are currently two implementations (CLAUDE.md bug 3):
- exams.services.regex_text_extractor.RegexTextExtractor: single upload
- exams.services.bulk_text_extraction.text_extraction: bulk insertion
R5 merges them; these tests must keep passing against the merged one.
"""

import datetime
import io
import logging

from django.test import SimpleTestCase
from PyPDF2 import PdfReader

from exams.services.regex_text_extractor import RegexTextExtractor
from exams.services.bulk_text_extraction import merge_pdfs, text_extraction
from tests.fixtures import fake_pdfs
from tests.fixtures.fake_pdfs import ANA, BETO

EXPECTED_ANA = {
    'id': ANA['id'],
    'name': 'Ana',
    'last_name': 'Ficticia Prueba',
    'birthdate': datetime.date(1980, 3, 5),
    'exam_date': datetime.date(2024, 1, 10),
}

EXTRACTORS = {
    'single': lambda content: RegexTextExtractor().extract(content),
    'bulk': text_extraction,
}


class ExtractionTest(SimpleTestCase):
    """Field-by-field checks on English, Spanish and broken PDFs, for both extractors."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        logging.disable(logging.CRITICAL)  # corrupt-file cases log expected errors

    @classmethod
    def tearDownClass(cls) -> None:
        logging.disable(logging.NOTSET)
        super().tearDownClass()

    def assert_fields(self, result: dict, expected: dict) -> None:
        for key, value in expected.items():
            self.assertEqual(result[key], value, f'field {key!r}')

    def test_english_layout(self) -> None:
        for label, extract in EXTRACTORS.items():
            with self.subTest(extractor=label):
                result = extract(fake_pdfs.english_exam_pdf())
                self.assert_fields(result, {**EXPECTED_ANA, 'gender': 'Female'})

    def test_spanish_layout(self) -> None:
        for label, extract in EXTRACTORS.items():
            with self.subTest(extractor=label):
                result = extract(fake_pdfs.spanish_exam_pdf())
                self.assert_fields(result, {**EXPECTED_ANA, 'gender': 'Femenino'})

    def test_missing_id_leaves_id_empty(self) -> None:
        for label, extract in EXTRACTORS.items():
            with self.subTest(extractor=label):
                result = extract(fake_pdfs.no_id_exam_pdf())
                self.assertEqual(result['id'], '')
                self.assertEqual(result['last_name'], 'Ficticia Prueba')

    def test_pdf_without_text_returns_empty_fields(self) -> None:
        for label, extract in EXTRACTORS.items():
            with self.subTest(extractor=label):
                result = extract(fake_pdfs.no_text_pdf())
                self.assertEqual(result['id'], '')
                self.assertEqual(result['name'], '')
                # Current drift: single returns None for missing dates, bulk returns ''.
                self.assertFalse(result['birthdate'])
                self.assertFalse(result['exam_date'])

    def test_single_extractor_survives_corrupt_file(self) -> None:
        result = RegexTextExtractor().extract(fake_pdfs.corrupt_pdf())
        self.assertEqual(result['id'], '')

    def test_bulk_extractor_raises_on_corrupt_file(self) -> None:
        # Current behavior: the bulk view catches this per folder (see test_bulk_insertion).
        with self.assertRaises(Exception):
            text_extraction(fake_pdfs.corrupt_pdf())

    def test_merge_pdfs_keeps_every_page_in_order(self) -> None:
        merged = merge_pdfs([fake_pdfs.english_exam_pdf(ANA), fake_pdfs.spanish_exam_pdf(BETO)])
        pages = PdfReader(io.BytesIO(merged)).pages
        self.assertEqual(len(pages), 2)
        self.assertIn(ANA['id'], pages[0].extract_text())
        self.assertIn(BETO['id'], pages[1].extract_text())
