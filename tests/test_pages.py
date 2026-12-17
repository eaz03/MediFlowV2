"""Every page loads for a logged-in user, and protected pages require login."""

from django.test import Client
from django.urls import reverse

from tests.base_test_case import BaseTestCase


class PagesTest(BaseTestCase):
    """Smoke test: no page crashes, and login protection is in place."""

    # URL names of pages that need no arguments.
    SIMPLE_PAGES = [
        'menu',
        'view_patients',
        'new_patient',
        'patient_extraction',
        'about',
        'tutorial',
        'administrator',
        'new_ophthalmologist',
        'create_user',
        'new_exam',
        'bulk_insertion',
        'statistics',
    ]

    # Pages that must redirect anonymous visitors to the login page.
    PROTECTED_PAGES = [
        'menu',
        'view_patients',
        'new_patient',
        'patient_extraction',
        'administrator',
        'new_ophthalmologist',
        'create_user',
        'new_exam',
        'bulk_insertion',
    ]

    PUBLIC_PAGES = ['login', 'register', 'about', 'tutorial']

    def test_simple_pages_load_when_logged_in(self) -> None:
        for name in self.SIMPLE_PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_pages_load_with_existing_data(self) -> None:
        patient = self.create_patient(doctor=self.doctor)
        self.create_exam(patient)
        for name in ['view_patients', 'administrator', 'statistics']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_analysis_page_loads(self) -> None:
        exam = self.create_exam(self.create_patient(doctor=self.doctor))
        response = self.client.get(reverse('view_pdf', args=[exam.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, exam.patient.identification)

    def test_analysis_page_404_for_missing_exam(self) -> None:
        self.assertEqual(self.client.get(reverse('view_pdf', args=[999999])).status_code, 404)

    def test_edit_pages_load(self) -> None:
        patient = self.create_patient()
        self.assertEqual(
            self.client.get(reverse('edit_patient', args=[patient.identification])).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('edit_ophthalmologist', args=[self.doctor.medical_license])).status_code, 200)

    def test_protected_pages_redirect_to_login(self) -> None:
        anonymous = Client()
        login_url = reverse('login')
        for name in self.PROTECTED_PAGES:
            with self.subTest(page=name):
                response = anonymous.get(reverse(name))
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response['Location'].startswith(login_url))

    def test_public_pages_load_without_login(self) -> None:
        anonymous = Client()
        for name in self.PUBLIC_PAGES:
            with self.subTest(page=name):
                self.assertEqual(anonymous.get(reverse(name)).status_code, 200)

    def test_next_exam_opens_first_unanalyzed_exam(self) -> None:
        exam = self.create_exam(self.create_patient())
        response = self.client.post(reverse('next_exam'))
        self.assertRedirects(response, reverse('view_pdf', args=[exam.id]))

    def test_next_exam_without_pending_exams_goes_to_list(self) -> None:
        response = self.client.post(reverse('next_exam'))
        self.assertRedirects(response, reverse('view_patients'))

    def test_logout_ends_session(self) -> None:
        self.client.get(reverse('logout'))
        response = self.client.get(reverse('menu'))
        self.assertEqual(response.status_code, 302)
