"""
Single exam upload (G9, FR-1): step 1 extracts and stores a temporary exam,
step 2 confirms the edited data and validates it.
"""

from django.urls import reverse

from exams.models import Exam
from clinic.models import Patient
from tests.base_test_case import BaseTestCase
from tests.fixtures import fake_pdfs
from tests.fixtures.fake_pdfs import ANA


class SingleUploadTest(BaseTestCase):
    """The two-step upload flow in exams.views.new_exam and ExamUploadService."""

    def upload(self, content: bytes, name: str = 'exam.pdf'):
        return self.client.post(reverse('exams:upload'), {
            'new_exam': '',
            'examFiles': fake_pdfs.as_upload(content, name),
            'doctor': self.doctor.id,
        })

    def confirm(self, exam: Exam, **overrides):
        data = {
            'validate_exam': '',
            'exam_id': exam.id,
            'patient_name': 'Ana',
            'patient_last_name': 'Ficticia Prueba',
            'patient_id': ANA['id'],
            'patient_email': 'ana@example.test',
            'patient_phone': '3000000000',
            'patient_age': '44',
            'patient_DOB': '1980-03-05',
            'patient_gender': 'Female',
            'patient_address': 'Calle Falsa 123',
            'patient_health': 'EPS Ficticia',
            'doctor': self.doctor.id,
            'exam_date': '2024-01-10',
            'apparatus': 'OCT',
            'exam_type': 'Nervio_optico',
        }
        data.update(overrides)
        return self.client.post(reverse('exams:upload'), data)

    def test_step1_extracts_data_and_creates_unvalidated_exam(self) -> None:
        response = self.upload(fake_pdfs.english_exam_pdf())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'exams/exam_form_valid.html')
        self.assertContains(response, ANA['id'])

        exam = Exam.objects.get()
        self.assertFalse(exam.is_validated)
        self.assertEqual(exam.patient.identification, ANA['id'])
        self.assertEqual(exam.patient.doctor, self.doctor)
        self.assertTrue(exam.file.name.startswith('uploads/'))

    def test_step1_reads_spanish_layout(self) -> None:
        self.upload(fake_pdfs.spanish_exam_pdf())
        self.assertEqual(Patient.objects.get().identification, ANA['id'])

    def test_step1_warns_when_the_file_name_contradicts_the_pdf(self) -> None:
        name = fake_pdfs.CARLA_FILENAME.replace('19580728', '19600101')
        response = self.upload(fake_pdfs.cirrus_exam_pdf(), name)
        self.assertContains(response, 'the file name has date of birth 1960-01-01')
        self.assertEqual(str(Patient.objects.get().date_of_birth), '1958-07-28')

    def test_step2_validates_and_saves_edits(self) -> None:
        self.upload(fake_pdfs.english_exam_pdf())
        exam = Exam.objects.get()

        response = self.confirm(exam, patient_address='Carrera Inventada 45')
        self.assertRedirects(response, reverse('dashboard:menu'))

        exam.refresh_from_db()
        self.assertTrue(exam.is_validated)
        self.assertEqual(exam.apparatus, 'OCT')
        self.assertEqual(exam.patient.address, 'Carrera Inventada 45')

    def test_step2_rejects_id_of_another_patient(self) -> None:
        self.create_patient({**ANA, 'id': '900000099'})
        self.upload(fake_pdfs.english_exam_pdf())
        exam = Exam.objects.get()

        response = self.confirm(exam, patient_id='900000099')
        self.assertEqual(response.status_code, 200)  # form shown again with the error
        exam.refresh_from_db()
        self.assertFalse(exam.is_validated)

    def test_existing_patient_is_reused(self) -> None:
        patient = self.create_patient()
        self.upload(fake_pdfs.english_exam_pdf())
        self.assertEqual(Patient.objects.count(), 1)
        self.assertEqual(Exam.objects.get().patient, patient)

    def test_rejects_pdf_without_patient_id(self) -> None:
        response = self.upload(fake_pdfs.no_id_exam_pdf())
        self.assertRedirects(response, reverse('exams:upload'))
        self.assertFalse(Exam.objects.exists())

    def test_rejects_pdf_without_text(self) -> None:
        response = self.upload(fake_pdfs.no_text_pdf())
        self.assertRedirects(response, reverse('exams:upload'))
        self.assertFalse(Exam.objects.exists())

    def test_rejects_non_pdf_file(self) -> None:
        response = self.upload(b'plain text', name='notes.txt')
        self.assertRedirects(response, reverse('exams:upload'))
        self.assertFalse(Exam.objects.exists())

    def test_rejects_missing_file(self) -> None:
        response = self.client.post(reverse('exams:upload'), {'new_exam': ''})
        self.assertRedirects(response, reverse('exams:upload'))
        self.assertFalse(Exam.objects.exists())
