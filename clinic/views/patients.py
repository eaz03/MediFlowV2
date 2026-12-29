"""Patient list, creation and deletion."""



from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from clinic.forms import AddPatientForm
from clinic.models import Ophthalmologist, Patient
from clinic.services.patient_list import paginate_patient_exams


@login_required
def view_patients(request):
    searchPatient = request.GET.get('searchPatient', '')
    selected_doctor_id = request.GET.get('doctor', '')

    # Single user type: all authenticated users share the same patient view.
    patients = Patient.objects.all()
    doctors = Ophthalmologist.objects.all()

    if selected_doctor_id.isdecimal():
        patients = patients.filter(doctor_id=selected_doctor_id)

    if searchPatient:
        try:
            search_id = int(searchPatient)
            patients = patients.filter(identification__icontains=str(search_id))
        except ValueError:
            patients = patients.filter(name__icontains=searchPatient) | patients.filter(last_name__icontains=searchPatient)

    page, patient_groups = paginate_patient_exams(patients, request.GET.get('page'))
    return render(request, 'clinic/view_patients.html', {
        'page': page,
        'page_range': page.paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1),
        'patient_groups': patient_groups,
        'searchPatient': searchPatient,
        'doctors': doctors,
        'selected_doctor_id': selected_doctor_id,
    })


@login_required
def new_patient(request):
    if request.method == 'POST':
        form = AddPatientForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Patient created successfully!')
            return redirect("dashboard:menu")
        else:
            messages.error(request, 'Something went wrong. Please verify and try again.')
    else:
        form = AddPatientForm()
    return render(request, 'clinic/new_patient.html', {'form': form})


@login_required
def delete_patient(request, pk):
    """Delete a patient (POST only), then return to `next` or the patient list."""
    if request.method == 'POST':
        patient = Patient.objects.filter(pk=pk).first()
        if patient:
            patient_name = patient.full_name()
            patient.delete()
            messages.success(request, f'Patient {patient_name} deleted successfully!')
        else:
            messages.error(request, 'Patient not found.')

    next_url = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts=None):
        return redirect(next_url)
    return redirect('clinic:patient_list')
