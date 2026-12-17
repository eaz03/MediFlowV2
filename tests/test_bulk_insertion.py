"""
Bulk insertion (G10, FR-14): patient folders of PDFs plus the Excel programming
sheet. Each folder becomes one patient and one merged exam; a bad folder must
not stop the others.
"""

import json

from django.urls import reverse

from exam.models import Exam
from ophthalmologist.models import Patient
from tests.base_test_case import BaseTestCase
from tests.fixtures import fake_excel, fake_pdfs
from tests.fixtures.fake_pdfs import ANA, BETO


def bulk_payload(folders: dict[str, list[tuple[str, bytes]]], sheet: bytes | None) -> dict:
    """
    Build the POST data the bulk page's JavaScript sends.

    folders: {"FOLDER NAME": [("file.pdf", pdf_bytes), ...]}
    """
    uploads = []
    structure = []
    for folder, files in folders.items():
        for name, content in files:
            uploads.append(fake_pdfs.as_upload(content, name))
            structure.append({'name': name, 'path': f'batch/{folder}/{name}', 'size': len(content)})
    data = {'examFolders': uploads, 'folderStructure': json.dumps(structure)}
    if sheet is not None:
        data['patientCSV'] = fake_excel.as_upload(sheet)
    return data


class BulkInsertionTest(BaseTestCase):
    """exam.views.bulk_insertion and its helpers."""

    def post(self, data: dict):
        return self.client.post(reverse('bulk_insertion'), data)

    def test_two_folders_create_two_patients_and_exams(self) -> None:
        response = self.post(bulk_payload({
            'ANA FICTICIA PRUEBA': [('ana1.pdf', fake_pdfs.english_exam_pdf(ANA)),
                                    ('ana2.pdf', fake_pdfs.no_id_exam_pdf(ANA))],
            'BETO INVENTADO EJEMPLO': [('beto.pdf', fake_pdfs.spanish_exam_pdf(BETO))],
        }, fake_excel.valid_sheet()))

        body = response.json()
        self.assertEqual(body['status'], 'success', body)
        self.assertEqual(body['summary']['created_records'], 2)

        ana = Patient.objects.get(identification=ANA['id'])
        self.assertEqual(ana.health_insurance, 'EPS Ficticia')  # from the Excel sheet
        self.assertEqual(ana.last_name, 'Ficticia Prueba')      # from the PDF
        exams = Exam.objects.filter(patient=ana)
        self.assertEqual(exams.count(), 1)                      # both PDFs merged into one exam
        self.assertTrue(exams.get().is_validated)
        self.assertTrue(Exam.objects.filter(patient__identification=BETO['id']).exists())

    def test_bad_folder_does_not_stop_the_others(self) -> None:
        response = self.post(bulk_payload({
            'ANA FICTICIA PRUEBA': [('ana.pdf', fake_pdfs.english_exam_pdf(ANA))],
            'SIN ID': [('noid.pdf', fake_pdfs.no_id_exam_pdf(BETO))],
        }, fake_excel.valid_sheet()))

        body = response.json()
        self.assertEqual(body['status'], 'partial_success', body)
        self.assertEqual(body['summary']['created_records'], 1)
        self.assertEqual([f['folder'] for f in body['failed_patients']], ['batch/SIN ID'])
        self.assertTrue(Exam.objects.filter(patient__identification=ANA['id']).exists())

    def test_corrupt_pdf_fails_only_its_folder(self) -> None:
        response = self.post(bulk_payload({
            'ANA FICTICIA PRUEBA': [('ana.pdf', fake_pdfs.english_exam_pdf(ANA))],
            'ROTO': [('broken.pdf', fake_pdfs.corrupt_pdf())],
        }, fake_excel.valid_sheet()))

        body = response.json()
        self.assertEqual(body['status'], 'partial_success', body)
        self.assertEqual(body['summary']['failed_folders'], 1)

    def test_missing_sheet_is_rejected(self) -> None:
        response = self.post(bulk_payload(
            {'ANA FICTICIA PRUEBA': [('ana.pdf', fake_pdfs.english_exam_pdf())]}, sheet=None))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Exam.objects.exists())

    def test_missing_files_are_rejected(self) -> None:
        response = self.post({
            'folderStructure': '[]',
            'patientCSV': fake_excel.as_upload(fake_excel.valid_sheet()),
        })
        self.assertEqual(response.status_code, 400)

    def test_broken_folder_structure_is_rejected(self) -> None:
        data = bulk_payload(
            {'ANA FICTICIA PRUEBA': [('ana.pdf', fake_pdfs.english_exam_pdf())]}, fake_excel.valid_sheet())
        data['folderStructure'] = '{not json'
        response = self.post(data)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Exam.objects.exists())

    def test_get_shows_upload_page(self) -> None:
        self.assertTemplateUsed(self.client.get(reverse('bulk_insertion')), 'bulk_insertion.html')
