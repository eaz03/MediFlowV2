"""Patient and doctor search for the admin panel."""


from clinic.models import Ophthalmologist, Patient


def search_patient(searchPatient):
    try:
        search_id = int(searchPatient)
        patients = Patient.objects.filter(identification__icontains = str(search_id))
    except ValueError:
        if searchPatient:
            patients = Patient.objects.filter(name__icontains = searchPatient)
            if not patients:
                patients = Patient.objects.filter(last_name__icontains = searchPatient)
        else:
            patients = Patient.objects.all()
    return patients


def search_doctor(searchDoctor):
    try:
        search_id = int(searchDoctor)
        doctors = Ophthalmologist.objects.filter(medical_license__icontains = str(search_id))
    except ValueError:
        if searchDoctor:
            doctors = Ophthalmologist.objects.filter(name__icontains = searchDoctor)
            if not doctors:
                doctors = Ophthalmologist.objects.filter(last_name__icontains = searchDoctor)
        else:
            doctors = Ophthalmologist.objects.all()
    return doctors
