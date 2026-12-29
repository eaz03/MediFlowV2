"""
Exam analysis and reports (G6, G8, FR-2, FR-3): saving an analysis, generating
the report PDF and downloading it.
"""

import os
from unittest import mock

from django.contrib.messages import get_messages
from django.urls import reverse

from exams.models import Exam
from exams.services.report import generate_analysis_pdf
from tests.base_test_case import BaseTestCase


def analysis_form(**overrides) -> dict:
    """A complete POST for the analysis page (view_pdf)."""
    data = {
        'patient_name': 'Ana',
        'patient_last_name': 'Ficticia Prueba',
        'patient_age': '44',
        'patient_gender': 'Female',
        'patient_date_of_birth': '1980-03-05',
        'patient_health_insurance': 'EPS Ficticia',
        'exam_date': '2024-01-10',
        'exam_type': 'nervio_optico',
        'apparatus': 'OCT',
        'result_analysis': 'Hallazgos ficticios para la prueba.',
    }
    data.update(overrides)
    return data


class AnalysisTest(BaseTestCase):
    """exams.views.view_pdf, exams.views.download and the report generator."""

    def setUp(self) -> None:
        super().setUp()
        self.patient = self.create_patient(doctor=self.doctor)
        self.exam = self.create_exam(self.patient)
        self.url = reverse('exams:analysis', args=[self.exam.id])

    # view_pdf writes its report to the relative path media/results/ (CLAUDE.md bug 4),
    # which would land in the real media folder, so the generator is replaced here.
    @mock.patch('exams.views.analysis.generate_analysis_pdf')
    def test_saving_marks_exam_analyzed(self, generate: mock.Mock) -> None:
        response = self.client.post(self.url, analysis_form())
        self.assertRedirects(response, reverse('clinic:patient_list'))

        self.exam.refresh_from_db()
        self.assertTrue(self.exam.is_analyzed)
        self.assertIsNotNone(self.exam.analysis_date)
        self.assertEqual(self.exam.result_analysis, 'Hallazgos ficticios para la prueba.')
        self.assertEqual(self.exam.exam_type, 'Nervio_optico')
        generate.assert_called_once()

    @mock.patch('exams.views.analysis.generate_analysis_pdf')
    def test_saving_updates_patient_data(self, generate: mock.Mock) -> None:
        self.client.post(self.url, analysis_form(patient_health_insurance='EPS Nueva'))
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.health_insurance, 'EPS Nueva')

    @mock.patch('exams.views.analysis.generate_analysis_pdf')
    def test_missing_field_saves_nothing(self, generate: mock.Mock) -> None:
        response = self.client.post(self.url, analysis_form(result_analysis=''))
        self.assertEqual(response.status_code, 200)
        # The warning is queued (it is not shown on this page: see test_known_bugs).
        queued = [str(message) for message in get_messages(response.wsgi_request)]
        self.assertTrue(any('Test result analysis' in message for message in queued), queued)

        self.exam.refresh_from_db()
        self.assertFalse(self.exam.is_analyzed)
        generate.assert_not_called()

    def test_report_generator_writes_a_pdf(self) -> None:
        self.exam.result_analysis = 'Conclusiones ficticias.'
        self.exam.apparatus = 'OCT'
        output = os.path.join(self.media_root, 'results', 'report.pdf')

        generate_analysis_pdf(self.exam, self.patient, output, self.doctor)

        with open(output, 'rb') as report:
            self.assertEqual(report.read(5), b'%PDF-')

    def test_report_generator_without_doctor(self) -> None:
        output = os.path.join(self.media_root, 'results', 'no_doctor.pdf')
        generate_analysis_pdf(self.exam, self.patient, output, None)
        self.assertTrue(os.path.exists(output))

    def test_download_returns_report_pdf(self) -> None:
        self.exam.result_analysis = 'Conclusiones ficticias.'
        self.exam.save()

        response = self.client.get(reverse('exams:download', args=[self.exam.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF-'))
        # Current behavior: downloading also marks the exam analyzed.
        self.assertTrue(Exam.objects.get(id=self.exam.id).is_analyzed)

    def test_download_missing_exam_is_404(self) -> None:
        self.assertEqual(self.client.get(reverse('exams:download', args=[999999])).status_code, 404)
