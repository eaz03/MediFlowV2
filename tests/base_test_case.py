"""
Shared setup for the safety-net tests.

Every test gets:
- a temporary database (Django's test runner; db.sqlite3 is never touched),
- a temporary MEDIA_ROOT, deleted after the test class finishes,
- a logged-in client (self.client) and one fictional doctor (self.doctor),
- quiet logging, so expected errors don't flood the output.

The import block is the only part that should change when R1 moves the models.
"""

import datetime
import logging
import shutil
import tempfile

from django.core.files.base import ContentFile
from django.test import TestCase, override_settings

from administrator.models import CustomUser
from exam.models import Exam
from ophthalmologist.models import Ophthalmologist, Patient
from tests.fixtures.fake_pdfs import ANA, english_exam_pdf

# Fast hashing: these tests don't need real password security.
FAST_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class BaseTestCase(TestCase):
    """Base class for all MediFlow tests: isolated media folder and a logged-in user."""

    media_root: str
    _media_override: override_settings

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.media_root = tempfile.mkdtemp(prefix='mediflow-test-media-')
        cls._media_override = override_settings(MEDIA_ROOT=cls.media_root)
        cls._media_override.enable()
        logging.disable(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls) -> None:
        logging.disable(logging.NOTSET)
        cls._media_override.disable()
        shutil.rmtree(cls.media_root, ignore_errors=True)
        super().tearDownClass()

    def setUp(self) -> None:
        self.doctor = Ophthalmologist.objects.create(
            name='Dora',
            last_name='Ficticia',
            email='dora.ficticia@example.test',
            medical_license='LIC-0001',
            specialty='Ophthalmology',
        )
        self.user = CustomUser.objects.create_user(
            email='tester@example.test',
            password='not-a-real-password',
            first_name='Test',
            last_name='User',
        )
        self.client.force_login(self.user)

    # --- helpers to create records directly, without going through the upload flow ---

    def create_patient(self, patient: dict = ANA, doctor: Ophthalmologist | None = None) -> Patient:
        """Create a fictional patient record."""
        return Patient.objects.create(
            name=patient['first_name'].capitalize(),
            last_name=patient['last_name'].title(),
            identification=patient['id'],
            date_of_birth=datetime.date(1980, 3, 5),
            age=44,
            gender='Female',
            health_insurance='EPS Ficticia',
            doctor=doctor,
        )

    def create_exam(
        self,
        patient: Patient,
        exam_date: datetime.date = datetime.date(2024, 1, 10),
        pdf_bytes: bytes | None = None,
        **fields,
    ) -> Exam:
        """Create a validated exam with a fake PDF stored in the temporary media folder."""
        exam = Exam(patient=patient, exam_date=exam_date, is_validated=True, **fields)
        exam.file.save('exam.pdf', ContentFile(pdf_bytes or english_exam_pdf()), save=False)
        exam.save()
        return exam
