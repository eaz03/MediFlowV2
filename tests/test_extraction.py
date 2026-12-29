"""The extractor used by single and bulk upload reads every known exam layout and file name."""

import datetime
import io
import logging

from django.test import SimpleTestCase
from PyPDF2 import PdfReader

from exams.services.pdf_merge import merge_pdfs
from exams.services.regex_text_extractor import RegexTextExtractor
from exams.services.text_extractor import TextExtractor
from exams.utils import parse_exam_filename
from tests.fixtures import fake_pdfs
from tests.fixtures.fake_pdfs import ANA, BETO, CARLA, CARLA_FILENAME, CARLA_SHORT_FILENAME

EXPECTED_ANA = {
    'id': ANA['id'],
    'name': 'Ana',
    'last_name': 'Ficticia Prueba',
    'birthdate': datetime.date(1980, 3, 5),
    'exam_date': datetime.date(2024, 1, 10),
    'warnings': [],
}
EXPECTED_CARLA = {
    'id': CARLA['id'],
    'name': 'Carla Maria del Rosario',
    'last_name': 'Supuesta Modelo',
    'birthdate': datetime.date(1958, 7, 28),
    'exam_date': datetime.date(2026, 9, 4),
    'gender': 'Female',
    'warnings': [],
}


class ExtractionTest(SimpleTestCase):
    """Field-by-field checks on every layout, on file names and on broken PDFs."""

    def extract(self, content: bytes, filename: str = 'exam.pdf') -> dict:
        return RegexTextExtractor().extract(content, filename)

    # ---------- layouts ----------

    def test_english_layout(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.english_exam_pdf()), {**EXPECTED_ANA, 'gender': 'Female'})

    def test_spanish_layout_is_day_first(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.spanish_exam_pdf()), {**EXPECTED_ANA, 'gender': 'Femenino'})

    def test_cirrus_layout_is_month_first(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.cirrus_exam_pdf()), EXPECTED_CARLA)

    def test_name_printed_around_its_label(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.cirrus_long_name_pdf()), EXPECTED_CARLA)

    def test_wellness_layout(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.cirrus_wellness_pdf()), {**EXPECTED_CARLA, 'gender': ''})

    def test_name_before_paciente_label(self) -> None:
        result = self.extract(fake_pdfs.build_pdf(['FICTICIA PRUEBA, ANA Paciente', f"ID de paciente {ANA['id']}"]))
        self.assertEqual((result['name'], result['last_name']), ('Ana', 'Ficticia Prueba'))

    def test_two_digit_birth_year_is_never_in_the_future(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.english_exam_pdf(BETO))['birthdate'], datetime.date(1965, 7, 20))

    def test_one_bad_date_does_not_lose_the_other(self) -> None:
        result = self.extract(fake_pdfs.cirrus_exam_pdf(['ID: 900000003 Exam Date: 9/4/2026', 'DOB: 45/45/1958']))
        self.assertIsNone(result['birthdate'])
        self.assertEqual(result['exam_date'], datetime.date(2026, 9, 4))

    def test_missing_id_leaves_id_empty(self) -> None:
        result = self.extract(fake_pdfs.no_id_exam_pdf())
        self.assertEqual((result['id'], result['last_name']), ('', 'Ficticia Prueba'))

    # ---------- file name ----------

    def test_file_name_is_parsed(self) -> None:
        expected = {key: value for key, value in EXPECTED_CARLA.items() if key != 'warnings'}
        self.assertEqual(parse_exam_filename(CARLA_FILENAME), expected)

    def test_report_time_is_not_taken_as_the_exam_date(self) -> None:
        self.assertIsNone(parse_exam_filename(CARLA_SHORT_FILENAME)['exam_date'])

    def test_other_file_names_are_ignored(self) -> None:
        for name in ('exam.pdf', 'ANA_PEREZ.pdf', 'scan_20260904135743.pdf', ''):
            self.assertIsNone(parse_exam_filename(name), name)

    def test_file_name_completes_missing_fields(self) -> None:
        cut_off = fake_pdfs.cirrus_wellness_pdf('SUPUESTA MODELO, CARLA MARIA DEL ROS...')
        self.assertEqual(self.extract(cut_off)['name'], '')
        self.assertEqual(self.extract(cut_off, CARLA_FILENAME), EXPECTED_CARLA)

    def test_file_name_settles_day_and_month_order(self) -> None:
        day_first = fake_pdfs.cirrus_exam_pdf(['ID: 900000003 Exam Date: 4/9/2026', 'DOB: 28/7/1958', 'Gender: Female'])
        self.assertEqual(self.extract(day_first, CARLA_FILENAME), EXPECTED_CARLA)

    def test_file_name_contradictions_are_warned_and_the_pdf_wins(self) -> None:
        result = self.extract(fake_pdfs.cirrus_exam_pdf(), CARLA_FILENAME.replace('20260904135743', '20260801135743'))
        self.assertEqual(result['exam_date'], datetime.date(2026, 9, 4))
        self.assertIn('exam date 2026-08-01', result['warnings'][0])

    def test_id_never_comes_from_the_file_name(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.no_text_pdf(), CARLA_FILENAME)['id'], '')

    # ---------- broken files and merging ----------

    def test_pdf_without_text_returns_empty_fields(self) -> None:
        self.assertEqual(self.extract(fake_pdfs.no_text_pdf()), {
            'id': '', 'name': '', 'last_name': '', 'birthdate': None, 'exam_date': None, 'gender': '',
            'warnings': []})

    def test_corrupt_file_raises_but_single_upload_survives(self) -> None:
        with self.assertRaises(Exception):
            self.extract(fake_pdfs.corrupt_pdf())
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.assertEqual(TextExtractor().extract(fake_pdfs.as_upload(fake_pdfs.corrupt_pdf()))['id'], '')

    def test_merge_pdfs_keeps_every_page_in_order(self) -> None:
        merged = merge_pdfs([fake_pdfs.english_exam_pdf(ANA), fake_pdfs.spanish_exam_pdf(BETO)])
        pages = PdfReader(io.BytesIO(merged)).pages
        self.assertEqual(len(pages), 2)
        self.assertIn(ANA['id'], pages[0].extract_text())
        self.assertIn(BETO['id'], pages[1].extract_text())
