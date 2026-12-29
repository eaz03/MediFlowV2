"""The analysis page and "next exam" shortcut."""


import json
import logging
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from clinic.models import Ophthalmologist
from exams.models import Exam
from exams.services.report import generate_analysis_pdf
from media.clinic_information.devices import devices
from media.clinic_information.exam_types import exam_types

logger = logging.getLogger(__name__)


@login_required
def next_exam(request):
    if request.method == 'POST':
        next_exams = Exam.objects.filter(is_analyzed=False)
        next_exam = next_exams.first()
        if next_exam:
            return redirect('exams:analysis', pk=next_exam.id)
    return redirect('clinic:patient_list')


@login_required
def view_pdf(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    exam_types_json = json.dumps(exam_types)
    exam_types_list = list(exam_types.keys())
    ophthalmologists = Ophthalmologist.objects.all()

    default_analysis = ''
    if request.method == 'POST':
        required_fields = {
            'patient_name': 'Patient name',
            'patient_last_name': 'Patient last name',
            'patient_age': 'Patient age',
            'patient_gender': 'Patient gender',
            'patient_date_of_birth': 'Date of birth',
            'patient_health_insurance': 'Health insurance',
            'exam_date': 'Test result date',
            'exam_type': 'Exam type',
            'apparatus': 'Device/Apparatus',
            'result_analysis': 'Test result analysis',
        }

        missing_fields = [label for key, label in required_fields.items() if not (request.POST.get(key) or '').strip()]
        if missing_fields:
            messages.error(request, f"Please fill in all fields before saving: {', '.join(missing_fields)}.")
            return render(request, 'exams/view_pdf.html', {
                'file': exam,
                'exam_types': exam_types_json,
                'exam_types_list': exam_types_list,
                'devices_list': devices,
                'ophthalmologists': ophthalmologists,
                'default_analysis': default_analysis,
            })

        try:
            with transaction.atomic():
            # Update patient data
                patient = exam.patient
                patient.name = request.POST.get('patient_name') or patient.name
                patient.last_name = request.POST.get('patient_last_name') or patient.last_name
                patient.email = request.POST.get('patient_email') or patient.email
                patient.phone = request.POST.get('patient_phone') or patient.phone
                patient.age = request.POST.get('patient_age') or patient.age
                patient.date_of_birth = request.POST.get('patient_date_of_birth') or patient.date_of_birth
                patient.gender = request.POST.get('patient_gender') or patient.gender
                patient.address = request.POST.get('patient_address') or patient.address
                patient.health_insurance = request.POST.get('patient_health_insurance') or patient.health_insurance

                doctor_id = request.POST.get('patient_doctor')
                if doctor_id:
                    try:
                        patient.doctor = Ophthalmologist.objects.get(id=doctor_id)
                    except Ophthalmologist.DoesNotExist:
                        messages.error(request, 'The selected doctor does not exist.')
                        raise

                patient.save()

                # Update exam data
                exam.result_analysis = request.POST.get('result_analysis') or ''
                exam_type = request.POST.get('exam_type') or exam.exam_type or ''
                exam.exam_type = exam_type.capitalize() if exam_type else exam.exam_type
                exam.apparatus = request.POST.get('apparatus') or exam.apparatus
                exam_date_value = request.POST.get('exam_date')
                if exam_date_value:
                    exam.exam_date = datetime.strptime(exam_date_value, '%Y-%m-%d').date()
                exam.is_analyzed = True
                exam.analysis_date = datetime.now().date()

                # Generate the report PDF with the analysis
                pdf_path = f'media/results/{exam.exam_type}_{patient.name}_{patient.last_name}.pdf'
                generate_analysis_pdf(exam, patient, pdf_path, patient.doctor)

                exam.save()

            messages.success(request, 'Analysis and patient data saved successfully!')
            return redirect('clinic:patient_list')
        except Exception:
            messages.error(request, 'Could not save the analysis. Please review the data and try again.')
    return render(request, 'exams/view_pdf.html', {
        'file': exam, 
        'exam_types': exam_types_json, 
        'exam_types_list': exam_types_list, 
        'devices_list': devices,
        'ophthalmologists': ophthalmologists,
        'default_analysis': default_analysis
    })
