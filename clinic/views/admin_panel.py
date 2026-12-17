"""The admin panel: doctors and patients side by side."""



from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from clinic.forms import EditPatientForm
from clinic.models import Patient
from clinic.services.search import search_doctor, search_patient
from exams.models import Exam


@login_required
def administrator(request):
    searchDoctor = request.GET.get('searchDoctor', '')
    doctors = search_doctor(searchDoctor)
    searchPatient = request.GET.get('searchPatient', '')
    patients = search_patient(searchPatient)
    paginator_patients = Paginator(patients, 10)
    files = Exam.objects.all()
    paginator_doctors = Paginator(doctors, 10)
    page_number = request.GET.get('page')
    page_patients = paginator_patients.get_page(page_number)
    page_doctors = paginator_doctors.get_page(page_number)
    return render(request, 'clinic/administrator.html', {'patients': patients, 'files': files, 
    'doctors': doctors, 'serachDoctor': searchDoctor, 'searchPatient': searchPatient, 
    'page_patients': page_patients, 'page_doctors': page_doctors})


@login_required
def edit_patient(request, identification):
    patient = get_object_or_404(Patient, identification=identification)
    
    if request.method == 'POST':
        form = EditPatientForm(request.POST, instance=patient)
        if form.is_valid():
            form.save()
            messages.success(request, 'Patient updated successfully!')
            return redirect('administrator')
        else:
            messages.error(request, 'Something went wrong. Please verify and try again.')
    else:
        form = EditPatientForm(instance=patient)
    
    return render(request, 'clinic/edit_patient.html', {'form': form})


# Deletes by national ID; the patient list deletes by primary key (unified in R8).
@login_required
def admin_delete_patient(request, identification):
    if request.method == 'POST':
        patient = Patient.objects.filter(identification=identification).first()
        if patient:
            patient.delete()
            messages.success(request, f'Patient with ID {identification} deleted successfully!')
        else:
            messages.error(request, f'Patient with ID {identification} not found.')
        return redirect('administrator')

    return redirect('administrator')
