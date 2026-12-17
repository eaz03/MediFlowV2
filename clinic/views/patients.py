"""Patient list, creation and deletion."""



from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import redirect, render

from clinic.forms import AddPatientForm
from clinic.models import Ophthalmologist, Patient
from exams.models import Exam


@login_required
def view_patients(request):
    searchPatient = request.GET.get('searchPatient', '')
    selected_doctor_id = request.GET.get('doctor', '')

    # Single user type: all authenticated users share the same patient view.
    patients = Patient.objects.all()
    doctors = Ophthalmologist.objects.all()

    if selected_doctor_id:
        patients = patients.filter(doctor_id=selected_doctor_id)

    if searchPatient:
        try:
            search_id = int(searchPatient)
            patients = patients.filter(identification__icontains=str(search_id))
        except ValueError:
            patients = patients.filter(name__icontains=searchPatient) | patients.filter(last_name__icontains=searchPatient)

    paginator_patients = Paginator(patients, 10)
    files = Exam.objects.all()
    page_number = request.GET.get('page')
    page_patients = paginator_patients.get_page(page_number)
    return render(request, 'clinic/view_patients.html', {'files':files, 'patients': patients, 'searchPatient': searchPatient, 'page_patients': page_patients, 'doctors': doctors, 'selected_doctor_id': selected_doctor_id})


@login_required
def new_patient(request):
    if request.method == 'POST':
        form = AddPatientForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Patient created successfully!')
            return redirect("menu")
        else:
            messages.error(request, 'Something went wrong. Please verify and try again.')
    else:
        form = AddPatientForm()
    return render(request, 'clinic/new_patient.html', {'form': form})


@login_required
def delete_patient(request, patient_id):
    try:
        patient = Patient.objects.get(id=patient_id)
    except Patient.DoesNotExist:
        messages.error(request, 'Patient not found.')
        return redirect('view_patients')
    
    if request.method == 'POST':
        patient_name = f"{patient.name} {patient.last_name}"
        patient.delete()
        messages.success(request, f'Patient {patient_name} deleted successfully!')
        return redirect('view_patients')
    else:
        return redirect('view_patients')
