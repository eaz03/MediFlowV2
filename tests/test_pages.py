"""Every page loads for a logged-in user, and protected pages require login."""

from django.test import Client
from django.urls import reverse

from tests.base_test_case import BaseTestCase


class PagesTest(BaseTestCase):
    """Smoke test: no page crashes, and login protection is in place."""

    # URL names of pages that need no arguments.
    SIMPLE_PAGES = [
        'dashboard:menu',
        'clinic:patient_list',
        'clinic:new_patient',
        'clinic:import_patients',
        'dashboard:about',
        'dashboard:tutorial',
        'clinic:admin_panel',
        'clinic:new_doctor',
        'accounts:create_user',
        'exams:upload',
        'exams:bulk_insertion',
        'dashboard:statistics',
    ]

    # Pages that must redirect anonymous visitors to the login page.
    PROTECTED_PAGES = [
        'dashboard:menu',
        'clinic:patient_list',
        'clinic:new_patient',
        'clinic:import_patients',
        'clinic:admin_panel',
        'clinic:new_doctor',
        'accounts:create_user',
        'exams:upload',
        'exams:bulk_insertion',
    ]

    PUBLIC_PAGES = ['accounts:login', 'accounts:register', 'dashboard:about', 'dashboard:tutorial']

    def test_simple_pages_load_when_logged_in(self) -> None:
        for name in self.SIMPLE_PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_pages_load_with_existing_data(self) -> None:
        patient = self.create_patient(doctor=self.doctor)
        self.create_exam(patient)
        for name in ['clinic:patient_list', 'clinic:admin_panel', 'dashboard:statistics']:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_analysis_page_loads(self) -> None:
        exam = self.create_exam(self.create_patient(doctor=self.doctor))
        response = self.client.get(reverse('exams:analysis', args=[exam.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, exam.patient.identification)

    def test_analysis_page_404_for_missing_exam(self) -> None:
        self.assertEqual(self.client.get(reverse('exams:analysis', args=[999999])).status_code, 404)

    def test_edit_pages_load(self) -> None:
        patient = self.create_patient()
        self.assertEqual(
            self.client.get(reverse('clinic:edit_patient', args=[patient.id])).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('clinic:edit_doctor', args=[self.doctor.id])).status_code, 200)

    def test_protected_pages_redirect_to_login(self) -> None:
        anonymous = Client()
        login_url = reverse('accounts:login')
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
        response = self.client.post(reverse('exams:next_exam'))
        self.assertRedirects(response, reverse('exams:analysis', args=[exam.id]))

    def test_next_exam_without_pending_exams_goes_to_list(self) -> None:
        response = self.client.post(reverse('exams:next_exam'))
        self.assertRedirects(response, reverse('clinic:patient_list'))

    def test_logout_ends_session(self) -> None:
        self.client.get(reverse('accounts:logout'))
        response = self.client.get(reverse('dashboard:menu'))
        self.assertEqual(response.status_code, 302)
