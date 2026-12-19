"""
Known bugs (CLAUDE.md §4), written as the CORRECT behavior and marked expectedFailure.

They fail today on purpose. When a fix lands, the test reports "unexpected
success": remove its @expectedFailure marker so it guards the fix from then on.
"""

from unittest import expectedFailure

from django.test import Client
from django.urls import reverse

from exams.services.regex_text_extractor import RegexTextExtractor
from exams.services.bulk_text_extraction import text_extraction
from clinic.models import Patient
from tests.base_test_case import BaseTestCase
from tests.fixtures import fake_pdfs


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

    # --- Bug 15: accounts without a first name ---

    @expectedFailure
    def test_user_without_first_name_can_open_pages(self) -> None:
        # base.html shows request.user.get_initial, which indexes first_name[0].
        self.user.first_name = ''
        self.user.save()
        self.assertEqual(self.client.get(reverse('menu')).status_code, 200)
