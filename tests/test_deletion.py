"""Deleting patients and doctors by primary key."""

from django.urls import reverse

from clinic.models import Ophthalmologist, Patient
from tests.base_test_case import BaseTestCase


class DeletionTest(BaseTestCase):
    """Deletes need POST and return to the page they came from."""

    def setUp(self) -> None:
        super().setUp()
        self.patient = self.create_patient()
        self.url = reverse('clinic:delete_patient', args=[self.patient.id])

    def test_patient_deleted_from_the_list(self) -> None:
        self.assertRedirects(self.client.post(self.url), reverse('clinic:patient_list'))
        self.assertFalse(Patient.objects.exists())

    def test_patient_deleted_from_the_admin_panel_returns_there(self) -> None:
        panel = reverse('clinic:admin_panel')
        self.assertRedirects(self.client.post(self.url, {'next': panel}), panel)
        self.assertFalse(Patient.objects.exists())

    def test_next_to_another_site_is_ignored(self) -> None:
        response = self.client.post(self.url, {'next': 'https://example.test/'})
        self.assertRedirects(response, reverse('clinic:patient_list'))

    def test_get_does_not_delete(self) -> None:
        self.client.get(self.url)
        self.client.get(reverse('clinic:delete_doctor', args=[self.doctor.id]))
        self.assertTrue(Patient.objects.exists())
        self.assertTrue(Ophthalmologist.objects.exists())

    def test_doctor_deleted(self) -> None:
        response = self.client.post(reverse('clinic:delete_doctor', args=[self.doctor.id]))
        self.assertRedirects(response, reverse('clinic:admin_panel'))
        self.assertFalse(Ophthalmologist.objects.exists())

    def test_missing_records_show_a_message(self) -> None:
        for name in ('clinic:delete_patient', 'clinic:delete_doctor'):
            with self.subTest(name=name):
                response = self.client.post(reverse(name, args=[999999]), follow=True)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'not found')
