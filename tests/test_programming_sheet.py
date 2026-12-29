"""The Excel programming sheet reader and the Excel-only patient import page."""

import io

from django.urls import reverse
from openpyxl import Workbook

from clinic.models import Patient
from clinic.services.programming_sheet import read_programming_sheet
from clinic.services.programming_sheet_error import ProgrammingSheetError
from clinic.utils.identification import normalize_identification
from clinic.utils.names import names_match
from tests.base_test_case import BaseTestCase
from tests.fixtures import fake_excel
from tests.fixtures.fake_pdfs import ANA, BETO


class ProgrammingSheetTest(BaseTestCase):
    """clinic.services.programming_sheet, clinic.utils, clinic.views.patient_import."""

    def read(self, content: bytes, name: str = 'programacion.xlsx'):
        return read_programming_sheet(fake_excel.as_upload(content, name))

    @staticmethod
    def workbook(rows: list[list]) -> bytes:
        """An .xlsx with exactly these rows (no standard header added)."""
        workbook = Workbook()
        for row in rows:
            workbook.active.append(row)
        buffer = io.BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    def test_valid_sheet(self) -> None:
        rows, problems = self.read(fake_excel.valid_sheet())
        self.assertEqual(problems, [])
        self.assertEqual(rows[ANA['id']].health_insurance, 'EPS Ficticia')
        self.assertEqual(rows[BETO['id']].age, 59)

    def test_header_below_a_title_and_without_accents(self) -> None:
        rows, problems = self.read(self.workbook([
            ['PROGRAMACION DE EXAMENES'],
            [],
            ['identificacion ', 'NOMBRE DEL PACIENTE', 'Entidad'],  # no Edad column
            [float(ANA['id']), 'ANA FICTICIA', 'EPS X'],            # ID stored as a number
        ]))
        self.assertEqual(problems, [])
        self.assertEqual(rows[ANA['id']].row_number, 4)
        self.assertIsNone(rows[ANA['id']].age)

    def test_missing_columns_raise(self) -> None:
        with self.assertRaises(ProgrammingSheetError):
            self.read(self.workbook([['Paciente', 'Documento'], ['ANA', '123']]))

    def test_xls_is_rejected_with_hint(self) -> None:
        with self.assertRaises(ProgrammingSheetError) as caught:
            self.read(b'old', name='programacion.xls')
        self.assertIn('.xlsx', caught.exception.hint)

    def test_normalize_identification(self) -> None:
        self.assertEqual(normalize_identification('CC - 1.234.567'), '1234567')
        self.assertEqual(normalize_identification(1234567.0), '1234567')
        self.assertIsNone(normalize_identification('CC - '))
        self.assertIsNone(normalize_identification(float('nan')))

    def test_names_match(self) -> None:
        self.assertTrue(names_match('ANA FICTICIA PRUEBA', 'Ana Ficticia Prueba'))
        self.assertTrue(names_match('Exams/ANA FICTICIA PRUEBA', 'Ficticia Prueba, Ana'))
        self.assertTrue(names_match('JOSÉ DE LA PEÑA', 'Jose Pena'))
        self.assertFalse(names_match('BETO INVENTADO', 'Ana Ficticia'))

    def test_import_page_imports_good_rows_and_lists_bad_ones(self) -> None:
        sheet = fake_excel.build_sheet(fake_excel.valid_rows() + [['CC - ', 'SIN NUMERO', 30, 'EPS']])
        response = self.client.post(reverse('clinic:import_patients'),
                                    {'patient_list': fake_excel.as_upload(sheet)})
        self.assertContains(response, '2 patient(s) created')
        self.assertContains(response, 'Row 4')
        self.assertEqual(Patient.objects.count(), 2)

    def test_import_page_reports_unreadable_file(self) -> None:
        response = self.client.post(reverse('clinic:import_patients'),
                                    {'patient_list': fake_excel.as_upload(b'nope')})
        self.assertContains(response, 'could not be opened')
        self.assertFalse(Patient.objects.exists())
