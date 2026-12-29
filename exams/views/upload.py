"""Single exam upload (two steps)."""


import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from clinic.models import Ophthalmologist
from exams.models import Exam
from exams.services.exam_upload_service import ExamUploadService

logger = logging.getLogger(__name__)


@login_required
def new_exam(request):
    """
    Two-step exam upload process:
    Step 1: Upload file → Extract data → Show form
    Step 2: Edit/confirm → Validate and save
    """
    service = ExamUploadService()

    if request.method == 'POST':
        if 'new_exam' in request.POST:
            # STEP 1: Extract and save temporary exam
            uploaded_file = request.FILES.get('examFiles')
            if not uploaded_file:
                messages.error(request, 'No file was uploaded')
                return redirect('exams:upload')

            doctor_id = request.POST.get('doctor')
            success, response_data = service.step1_extract_and_save(uploaded_file, doctor_id)

            if not success:
                messages.error(request, response_data.get('error', 'Failed to process file'))
                return redirect('exams:upload')

            for warning in response_data['extracted_data'].get('warnings', []):
                messages.warning(request, warning)

            # Render form with extracted data
            exam = Exam.objects.get(id=response_data['exam_id'])
            return render(request, 'exams/exam_form_valid.html', {
                'exam_id': response_data['exam_id'],
                'exam': exam,
                'extracted_data': response_data['extracted_data'],
                'patient_data': response_data['patient'],
                'ophthalmologists': response_data['ophthalmologists'],
            })

        elif 'validate_exam' in request.POST:
            # STEP 2: Validate and save exam
            exam_id = request.POST.get('exam_id')
            if not exam_id:
                messages.error(request, 'Invalid exam ID')
                return redirect('exams:upload')

            # Prepare form data
            form_data = {
                'patient_name': request.POST.get('patient_name'),
                'patient_last_name': request.POST.get('patient_last_name'),
                'patient_identification': request.POST.get('patient_id'),
                'patient_email': request.POST.get('patient_email'),
                'patient_phone': request.POST.get('patient_phone'),
                'patient_age': request.POST.get('patient_age'),
                'patient_date_of_birth': request.POST.get('patient_DOB'),
                'patient_gender': request.POST.get('patient_gender'),
                'patient_address': request.POST.get('patient_address'),
                'patient_health_insurance': request.POST.get('patient_health'),
                'patient_doctor': request.POST.get('doctor'),
                'exam_date': request.POST.get('exam_date'),
                'apparatus': request.POST.get('apparatus'),
                'exam_type': request.POST.get('exam_type'),
            }

            success, error_msg = service.step2_validate_and_save(int(exam_id), form_data)

            if not success:
                messages.error(request, error_msg or 'Failed to save exam')
                # Reload form for re-editing
                exam = Exam.objects.get(id=exam_id)
                patient_data = {
                    'id': exam.patient.id,
                    'name': exam.patient.name,
                    'last_name': exam.patient.last_name,
                    'identification': exam.patient.identification,
                    'age': exam.patient.age,
                    'date_of_birth': exam.patient.date_of_birth.isoformat() if exam.patient.date_of_birth else None,
                    'gender': exam.patient.gender,
                    'doctor': exam.patient.doctor.id if exam.patient.doctor else None,
                    'email': exam.patient.email,
                    'address': exam.patient.address,
                    'phone': exam.patient.phone,
                }
                ophthalmologists = [
                    {'id': doc.id, 'name': f"{doc.name} {doc.last_name}"}
                    for doc in Ophthalmologist.objects.all()
                ]
                return render(request, 'exams/exam_form_valid.html', {
                    'exam_id': exam.id,
                    'exam': exam,
                    'extracted_data': form_data,
                    'patient_data': patient_data,
                    'ophthalmologists': ophthalmologists,
                })

            messages.success(request, 'Exam uploaded successfully!')
            return redirect('dashboard:menu')

    # GET request: show initial upload form
    return render(request, 'exams/new_exam.html')
