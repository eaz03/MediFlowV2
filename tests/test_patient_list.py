"""Patient list: one row per exam, patients without exams, and pagination."""

import datetime

from django.urls import reverse

from clinic.models import Patient
from tests.base_test_case import BaseTestCase


class PatientListTest(BaseTestCase):
    """The table keeps its shape whatever the number of exams or pages."""

    def add_patients(self, count: int) -> None:
        Patient.objects.bulk_create(
            Patient(name=f'Nombre{i:03}', last_name='Prueba', identification=str(90000 + i),
                    gender='Female', health_insurance='Ninguna')
            for i in range(count)
        )

    def get_list(self, **params):
        return self.client.get(reverse('clinic:patient_list'), params)

    def test_one_row_per_exam_newest_first(self) -> None:
        patient = self.create_patient()
        old = self.create_exam(patient, exam_date=datetime.date(2023, 1, 1))
        undated = self.create_exam(patient, exam_date=None)
        new = self.create_exam(patient, exam_date=datetime.date(2025, 1, 1))
        response = self.get_list()
        html = response.content.decode()
        self.assertEqual(html.count('<tr'), 4)  # header + 3 exams
        self.assertEqual(html.count('</tr>'), 4)
        self.assertEqual(html.count('rowspan="3"'), 4)
        self.assertEqual(response.context['patient_groups'], [{'patient': patient, 'exams': [new, old, undated]}])
        self.assertContains(response, 'No date')

    def test_patient_without_exams_next_to_one_with_exams(self) -> None:
        self.create_exam(self.create_patient())
        self.add_patients(1)
        response = self.get_list()
        html = response.content.decode()
        self.assertContains(response, 'No exams', count=1)
        self.assertContains(response, 'Delete Patient', count=2)
        self.assertEqual(html.count('<tr'), 3)
        self.assertEqual(html.count('</tr>'), 3)

    def test_many_exams_spread_over_pages(self) -> None:
        patient = self.create_patient()
        exams = {self.create_exam(patient).id for _ in range(23)}
        seen = []
        for number in (1, 2, 3):
            response = self.get_list(page=number)
            self.assertContains(response, patient.identification)
            seen += [exam.id for group in response.context['patient_groups'] for exam in group['exams']]
        self.assertEqual(response.context['page'].paginator.num_pages, 3)
        self.assertEqual(len(seen), 23)
        self.assertEqual(set(seen), exams)

    def test_many_pages_are_shortened_and_show_every_patient_once(self) -> None:
        self.add_patients(300)
        response = self.get_list(page=15)
        for number in (1, 13, 14, 16, 17, 30):
            self.assertContains(response, f'href="?page={number}"')
        self.assertNotContains(response, 'href="?page=5"')
        self.assertContains(response, '…', count=2)
        seen = [group['patient'].id for number in range(1, 31)
                for group in self.get_list(page=number).context['patient_groups']]
        self.assertEqual(len(seen), 300)
        self.assertEqual(len(set(seen)), 300)

    def test_page_links_keep_search_and_doctor(self) -> None:
        self.add_patients(25)
        Patient.objects.update(doctor=self.doctor)
        response = self.get_list(searchPatient='Prueba', doctor=self.doctor.id)
        self.assertContains(response, f'?searchPatient=Prueba&amp;doctor={self.doctor.id}&amp;page=2')

    def test_no_page_links_on_a_single_page(self) -> None:
        self.add_patients(3)
        self.assertNotContains(self.get_list(), 'class="pagination"')

    def test_odd_parameters_do_not_break_the_page(self) -> None:
        self.add_patients(11)
        for params in ({'page': 'abc'}, {'page': 999}, {'doctor': 'abc'}, {'searchPatient': 'nobody'}):
            with self.subTest(params=params):
                self.assertEqual(self.get_list(**params).status_code, 200)

    def test_query_count_does_not_grow_with_exams(self) -> None:
        patient = self.create_patient(doctor=self.doctor)
        for _ in range(8):
            self.create_exam(patient)
        # session, user, count, rows, patients + doctor, exams
        with self.assertNumQueries(6):
            self.get_list()
