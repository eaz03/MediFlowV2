"""
Known bugs (CLAUDE.md §4), written as the CORRECT behavior and marked expectedFailure.

They fail today on purpose. When a fix lands, the test reports "unexpected
success": remove its @expectedFailure marker so it guards the fix from then on.
"""

import json
from unittest import expectedFailure

from django.test import Client
from django.urls import reverse

from exams.models import Exam
from exams.services.regex_text_extractor import RegexTextExtractor
from exams.services.bulk_text_extraction import text_extraction
from clinic.models import Patient
from tests.base_test_case import BaseTestCase
from tests.fixtures import fake_excel, fake_pdfs
from tests.fixtures.fake_pdfs import ANA, BETO


def bulk_payload(folders: dict[str, list[tuple[str, bytes]]], sheet: bytes) -> dict:
    """Same shape as the bulk page's JavaScript sends (see test_bulk_insertion)."""
    uploads, structure = [], []
    for folder, files in folders.items():
        for name, content in files:
            uploads.append(fake_pdfs.as_upload(content, name))
            structure.append({'name': name, 'path': f'batch/{folder}/{name}', 'size': len(content)})
    return {
        'examFolders': uploads,
        'folderStructure': json.dumps(structure),
        'patientCSV': fake_excel.as_upload(sheet),
    }


class KnownBugsTest(BaseTestCase):
    """One test per documented bug. Bug numbers refer to CLAUDE.md §4."""

    # --- Bug 1: exam list ---

    @expectedFailure
    def test_exam_list_shows_one_row_per_exam(self) -> None:
        patient = self.create_patient()
        self.create_exam(patient)
        self.create_exam(patient)
        html = self.client.get(reverse('view_patients')).content.decode()
        # Header row + one row per exam. Today both exams share the patient's row.
        self.assertEqual(html.count('<tr'), 3)

    # --- Bug 2: bulk insertion ---

    @expectedFailure
    def test_malformed_excel_row_does_not_abort_batch(self) -> None:
        response = self.client.post(reverse('bulk_insertion'), bulk_payload(
            {'ANA FICTICIA PRUEBA': [('ana.pdf', fake_pdfs.english_exam_pdf(ANA))]},
            fake_excel.sheet_with_malformed_row(),
        ))
        self.assertNotEqual(response.status_code, 400)
        self.assertTrue(Exam.objects.filter(patient__identification=ANA['id']).exists())

    @expectedFailure
    def test_reupload_does_not_overwrite_analyzed_exam(self) -> None:
        payload = {'ANA FICTICIA PRUEBA': [('ana.pdf', fake_pdfs.english_exam_pdf(ANA))]}
        self.client.post(reverse('bulk_insertion'), bulk_payload(payload, fake_excel.valid_sheet()))
        exam = Exam.objects.get()
        exam.is_analyzed = True
        exam.result_analysis = 'Ya analizado.'
        exam.save()
        original_file = exam.file.name

        self.client.post(reverse('bulk_insertion'), bulk_payload(payload, fake_excel.valid_sheet()))

        exam.refresh_from_db()
        self.assertEqual(exam.file.name, original_file)

    @expectedFailure
    def test_conflicting_ids_in_one_folder_are_reported(self) -> None:
        response = self.client.post(reverse('bulk_insertion'), bulk_payload(
            {'MEZCLA': [('ana.pdf', fake_pdfs.english_exam_pdf(ANA)),
                        ('beto.pdf', fake_pdfs.english_exam_pdf(BETO))]},
            fake_excel.valid_sheet(),
        ))
        # Today one ID is picked silently and the folder counts as a success.
        self.assertEqual(response.json()['status'], 'partial_success')

    # --- Bug 3: two extractors drift apart ---

    @expectedFailure
    def test_extractors_agree_on_pdf_without_text(self) -> None:
        single = RegexTextExtractor().extract(fake_pdfs.no_text_pdf())
        bulk = text_extraction(fake_pdfs.no_text_pdf())
        self.assertEqual(single, bulk)  # single uses None for missing dates, bulk uses ''

    # --- Bug 8: login protection ---

    @expectedFailure
    def test_statistics_requires_login(self) -> None:
        response = Client().get(reverse('statistics'))
        self.assertEqual(response.status_code, 302)

    # --- Bug 11: doctor management ---

    @expectedFailure
    def test_deleting_doctor_keeps_their_patients(self) -> None:
        patient = self.create_patient(doctor=self.doctor)
        self.create_exam(patient)
        self.client.post(reverse('delete_ophthalmologist', args=[self.doctor.medical_license]))
        self.assertTrue(Patient.objects.filter(id=patient.id).exists())

    # --- Bug 12: analysis page feedback ---

    @expectedFailure
    def test_analysis_page_shows_missing_field_warning(self) -> None:
        exam = self.create_exam(self.create_patient())
        response = self.client.post(reverse('view_pdf', args=[exam.id]), {'result_analysis': ''})
        self.assertContains(response, 'Please fill in all fields')
