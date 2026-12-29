"""
Known bugs (CLAUDE.md §4), written as the CORRECT behavior and marked expectedFailure.

They fail today on purpose. When a fix lands, the test reports "unexpected
success": remove its @expectedFailure marker so it guards the fix from then on.
"""

from unittest import expectedFailure

from django.test import Client
from django.urls import reverse

from clinic.models import Patient
from tests.base_test_case import BaseTestCase


class KnownBugsTest(BaseTestCase):
    """One test per documented bug. Bug numbers refer to CLAUDE.md §4."""

    # --- Bug 8: login protection ---

    @expectedFailure
    def test_statistics_requires_login(self) -> None:
        response = Client().get(reverse('dashboard:statistics'))
        self.assertEqual(response.status_code, 302)

    # --- Bug 11: doctor management ---

    @expectedFailure
    def test_deleting_doctor_keeps_their_patients(self) -> None:
        patient = self.create_patient(doctor=self.doctor)
        self.create_exam(patient)
        self.client.post(reverse('clinic:delete_doctor', args=[self.doctor.id]))
        self.assertTrue(Patient.objects.filter(id=patient.id).exists())

    # --- Bug 12: analysis page feedback ---

    @expectedFailure
    def test_analysis_page_shows_missing_field_warning(self) -> None:
        exam = self.create_exam(self.create_patient())
        response = self.client.post(reverse('exams:analysis', args=[exam.id]), {'result_analysis': ''})
        self.assertContains(response, 'Please fill in all fields')

    # --- Bug 15: accounts without a first name ---

    @expectedFailure
    def test_user_without_first_name_can_open_pages(self) -> None:
        # base.html shows request.user.get_initial, which indexes first_name[0].
        self.user.first_name = ''
        self.user.save()
        self.assertEqual(self.client.get(reverse('dashboard:menu')).status_code, 200)
