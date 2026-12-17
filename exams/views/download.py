"""Report download."""


import logging
import os
from datetime import datetime

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404

from exams.models import Exam
from exams.services.report import generate_analysis_pdf

logger = logging.getLogger(__name__)


@login_required
def download(request, path):
    exam = get_object_or_404(Exam, pk=path)
    exam.result_analysis = exam.result_analysis
    exam.is_analyzed = True
    exam.analysis_date = datetime.now()
    patient = exam.patient
    exam_date_for_name = exam.exam_date.strftime('%Y-%m-%d') if exam.exam_date else datetime.now().date().strftime('%Y-%m-%d')

    file_name = f'{exam.exam_type}_{patient.name}_{patient.last_name}_{exam_date_for_name}.pdf'
    file_path = os.path.join(settings.MEDIA_ROOT, file_name)
    generate_analysis_pdf(exam, patient, file_path, patient.doctor)

    exam.save()

    with open(file_path, "rb") as fh:
        response = HttpResponse(fh.read(), content_type="application/pdf")
        response['Content-Disposition'] = 'inline; filename=' + os.path.basename(file_path)
        return response
