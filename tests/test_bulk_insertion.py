"""
Bulk insertion (G10, FR-14). The page first sends the programming sheet, then one
request per patient folder. The patient comes from the ID printed in the PDFs; the
folder name and the sheet are cross-checks. A bad folder never affects another.
"""

from django.urls import reverse
from PyPDF2 import PdfReader

from clinic.models import Patient
from exams.models import Exam
from tests.base_test_case import BaseTestCase
from tests.fixtures import fake_excel, fake_pdfs
from tests.fixtures.fake_pdfs import ANA, BETO

ANA_FOLDER = 'ANA FICTICIA PRUEBA'
BETO_FOLDER = 'BETO INVENTADO EJEMPLO'


class BulkInsertionTest(BaseTestCase):
    """exams.views.bulk_insertion endpoints and exams.services.bulk_insertion."""

    # ---------- helpers ----------

    def upload_sheet(self, sheet: bytes | None = None) -> dict:
        content = fake_excel.valid_sheet() if sheet is None else sheet
        return self.client.post(reverse('exams:bulk_insertion_sheet'), {'sheet': fake_excel.as_upload(content)}).json()

    def import_folder(self, folder: str, files: list[tuple[str, bytes]], token: str | None = None) -> dict:
        token = token or self.upload_sheet()['token']
        response = self.client.post(reverse('exams:bulk_insertion_folder'), {
            'sheet_token': token,
            'folder': folder,
            'pdfs': [fake_pdfs.as_upload(content, name) for name, content in files],
        })
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()['result']

    # ---------- page and sheet ----------

    def test_get_shows_upload_page(self) -> None:
        response = self.client.get(reverse('exams:bulk_insertion'))
        self.assertTemplateUsed(response, 'exams/bulk_insertion.html')
        self.assertContains(response, 'exams/bulk_insertion.js')

    def test_sheet_is_checked_and_rows_returned(self) -> None:
        body = self.upload_sheet()
        self.assertEqual(body['status'], 'ok')
        self.assertEqual({row['id'] for row in body['rows']}, {ANA['id'], BETO['id']})
        self.assertEqual(body['problems'], [])
        self.assertFalse(Patient.objects.exists())  # checking the sheet creates nothing

    def test_bad_sheet_rows_are_reported_not_fatal(self) -> None:
        sheet = fake_excel.build_sheet(fake_excel.valid_rows() + [
            ['CC - ', 'SIN NUMERO', 30, 'EPS'],
            [f"CC - {ANA['id']}", 'ANA REPETIDA', 44, 'EPS'],
            ['900000003', 'CARLA SIN GUION', None, None],   # bare number: accepted
        ])
        body = self.upload_sheet(sheet)
        self.assertEqual(body['status'], 'ok')
        self.assertEqual(len(body['rows']), 3)
        self.assertEqual([problem['item'] for problem in body['problems']], ['Row 4', 'Row 5'])
        self.assertEqual(body['problems'][0]['error'], 'No ID number ("CC - ")')
        self.assertIn('row 2', body['problems'][1]['error'])

    def test_unreadable_sheet_is_rejected(self) -> None:
        response = self.client.post(reverse('exams:bulk_insertion_sheet'),
                                    {'sheet': fake_excel.as_upload(b'not a spreadsheet')})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['status'], 'error')

    def test_unknown_sheet_token_is_rejected(self) -> None:
        response = self.client.post(reverse('exams:bulk_insertion_folder'), {
            'sheet_token': 'nope', 'folder': ANA_FOLDER,
            'pdfs': [fake_pdfs.as_upload(fake_pdfs.english_exam_pdf(ANA), 'a.pdf')],
        })
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Exam.objects.exists())

    # ---------- a folder that works ----------

    def test_folder_creates_patient_and_one_merged_exam(self) -> None:
        result = self.import_folder(ANA_FOLDER, [('a1.pdf', fake_pdfs.english_exam_pdf(ANA)),
                                                 ('a2.pdf', fake_pdfs.no_id_exam_pdf(ANA))])
        self.assertEqual(result['status'], 'saved', result)
        self.assertTrue(result['patient_created'])
        self.assertEqual(result['warnings'], [])

        ana = Patient.objects.get(identification=ANA['id'])
        self.assertEqual(ana.health_insurance, 'EPS Ficticia')  # from the sheet
        self.assertEqual(ana.last_name, 'Ficticia Prueba')      # from the PDF
        exam = Exam.objects.get(patient=ana)
        self.assertTrue(exam.is_validated)
        self.assertEqual(len(exam.file_hash), 64)
        self.assertEqual(len(PdfReader(exam.file.path).pages), 2)

    def test_same_file_names_in_two_folders(self) -> None:
        token = self.upload_sheet()['token']
        self.import_folder(ANA_FOLDER, [('exam.pdf', fake_pdfs.english_exam_pdf(ANA))], token)
        self.import_folder(BETO_FOLDER, [('exam.pdf', fake_pdfs.spanish_exam_pdf(BETO))], token)
        self.assertEqual(Exam.objects.filter(patient__identification=ANA['id']).count(), 1)
        self.assertEqual(Exam.objects.filter(patient__identification=BETO['id']).count(), 1)

    def test_folder_name_is_only_a_cross_check(self) -> None:
        result = self.import_folder('NOMBRE EQUIVOCADO', [('a.pdf', fake_pdfs.english_exam_pdf(ANA))])
        self.assertEqual(result['status'], 'saved')
        self.assertEqual(len(result['warnings']), 1)
        self.assertIn('folder name', result['warnings'][0])
        self.assertTrue(Patient.objects.filter(identification=ANA['id']).exists())

    def test_id_missing_from_sheet_is_a_warning(self) -> None:
        sheet = fake_excel.build_sheet([fake_excel.valid_rows()[1]])  # Beto only
        token = self.upload_sheet(sheet)['token']
        result = self.import_folder(ANA_FOLDER, [('a.pdf', fake_pdfs.english_exam_pdf(ANA))], token)
        self.assertEqual(result['status'], 'saved')
        self.assertIn('not in the programming sheet', ' '.join(result['warnings']))

    def test_existing_patient_is_completed_not_overwritten(self) -> None:
        existing = Patient.objects.create(identification=ANA['id'], name='Ana María', last_name='Ficticia',
                                          gender='', health_insurance='Vieja EPS')
        self.import_folder(ANA_FOLDER, [('a.pdf', fake_pdfs.english_exam_pdf(ANA))])
        existing.refresh_from_db()
        self.assertEqual(existing.name, 'Ana María')            # kept
        self.assertEqual(existing.gender, 'Female')              # empty field filled
        self.assertEqual(existing.health_insurance, 'EPS Ficticia')  # current sheet wins

    def test_cirrus_exports_are_read_completely(self) -> None:
        result = self.import_folder('CARLA MARIA DEL ROSARIO SUPUESTA MODELO', [
            (fake_pdfs.CARLA_FILENAME, fake_pdfs.cirrus_long_name_pdf()),
            (fake_pdfs.CARLA_SHORT_FILENAME, fake_pdfs.cirrus_exam_pdf()),
            ('wellness.pdf', fake_pdfs.cirrus_wellness_pdf('SUPUESTA MODELO, CARLA MARIA DEL ROS...'))])
        self.assertEqual(result['status'], 'saved', result)
        self.assertEqual(len(result['warnings']), 1, result['warnings'])  # only: not in the sheet
        exam = Exam.objects.get()
        self.assertEqual(str(exam.exam_date), '2026-09-04')
        self.assertEqual(str(exam.patient.date_of_birth), '1958-07-28')
        self.assertEqual(exam.patient.full_name(), 'Carla Maria del Rosario Supuesta Modelo')

    def test_file_name_contradiction_is_warned(self) -> None:
        name = fake_pdfs.CARLA_FILENAME.replace('900000003', '900000009')
        result = self.import_folder('CARLA SUPUESTA', [(name, fake_pdfs.cirrus_exam_pdf())])
        self.assertEqual(result['patient_id'], '900000003')  # the printed ID wins
        self.assertIn('the file name has ID 900000009', ' '.join(result['warnings']))

    # ---------- merge problems ----------

    def test_pdfs_of_different_patients_fail_the_folder(self) -> None:
        result = self.import_folder('MEZCLA', [('ana.pdf', fake_pdfs.english_exam_pdf(ANA)),
                                               ('beto.pdf', fake_pdfs.english_exam_pdf(BETO))])
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(result['stage'], 'identify')
        self.assertIn(ANA['id'], result['error'])
        self.assertIn(BETO['id'], result['error'])
        self.assertFalse(Exam.objects.exists())
        self.assertFalse(Patient.objects.exists())

    def test_disagreeing_fields_are_warned(self) -> None:
        later = dict(ANA, exam_en='12-Jan-24')
        result = self.import_folder(ANA_FOLDER, [('a.pdf', fake_pdfs.english_exam_pdf(ANA)),
                                                 ('b.pdf', fake_pdfs.english_exam_pdf(ANA)),
                                                 ('c.pdf', fake_pdfs.english_exam_pdf(later))])
        self.assertEqual(result['status'], 'saved')
        self.assertIn('exam date', ' '.join(result['warnings']))
        self.assertEqual(str(Exam.objects.get().exam_date), '2024-01-10')  # the majority value

    def test_folder_without_id_fails(self) -> None:
        result = self.import_folder('SIN ID', [('noid.pdf', fake_pdfs.no_id_exam_pdf(BETO))])
        self.assertEqual((result['status'], result['stage']), ('failed', 'identify'))

    def test_pdf_without_text_fails_with_ocr_hint(self) -> None:
        result = self.import_folder('ESCANEO', [('scan.pdf', fake_pdfs.no_text_pdf())])
        self.assertEqual(result['status'], 'failed')
        self.assertIn('OCR', result['hint'])

    def test_corrupt_pdf_fails_only_its_folder(self) -> None:
        token = self.upload_sheet()['token']
        broken = self.import_folder('ROTO', [('broken.pdf', fake_pdfs.corrupt_pdf())], token)
        good = self.import_folder(ANA_FOLDER, [('a.pdf', fake_pdfs.english_exam_pdf(ANA))], token)
        self.assertEqual((broken['status'], broken['stage']), ('failed', 'read'))
        self.assertIn('broken.pdf', broken['error'])
        self.assertEqual(good['status'], 'saved')

    # ---------- never overwrite ----------

    def test_reupload_is_skipped_and_keeps_analyzed_exam(self) -> None:
        files = [('a.pdf', fake_pdfs.english_exam_pdf(ANA))]
        self.import_folder(ANA_FOLDER, files)
        exam = Exam.objects.get()
        exam.is_analyzed, exam.result_analysis = True, 'Ya analizado.'
        exam.save()
        original_file = exam.file.name

        result = self.import_folder(ANA_FOLDER, files)

        self.assertEqual(result['status'], 'skipped')
        self.assertEqual(result['exam_id'], exam.id)
        exam.refresh_from_db()
        self.assertEqual((exam.file.name, exam.result_analysis), (original_file, 'Ya analizado.'))
        self.assertEqual(Exam.objects.count(), 1)

    def test_new_file_same_date_becomes_a_new_exam(self) -> None:
        self.import_folder(ANA_FOLDER, [('a.pdf', fake_pdfs.english_exam_pdf(ANA))])
        result = self.import_folder(ANA_FOLDER, [('a.pdf', fake_pdfs.spanish_exam_pdf(ANA))])
        self.assertEqual(result['status'], 'saved')
        self.assertIn('already has an exam on 2024-01-10', ' '.join(result['warnings']))
        self.assertEqual(Exam.objects.count(), 2)

    def test_exams_without_date_never_overwrite_each_other(self) -> None:
        def undated(label: str) -> bytes:
            return fake_pdfs.build_pdf(['Name: FICTICIA PRUEBA, ANA', f"ID: {ANA['id']}", label])

        self.import_folder(ANA_FOLDER, [('a.pdf', undated('primero'))])
        self.import_folder(ANA_FOLDER, [('b.pdf', undated('segundo'))])
        self.assertEqual(Exam.objects.filter(exam_date=None).count(), 2)
