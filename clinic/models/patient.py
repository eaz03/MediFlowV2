from django.db import models

from clinic.models.ophthalmologist import Ophthalmologist


class Patient(models.Model):
    """
    PATIENT ATTRIBUTES
    - id: int - Primary key (auto-generated)
    - name: str - First name (max 50 chars)
    - last_name: str - Last name (max 50 chars)
    - identification: str - National ID number (unique, max 50 chars)
    - email: str - Email address (optional)
    - phone: str - Phone number (max 10 chars, optional)
    - age: int - Age in years (optional)
    - date_of_birth: date - Date of birth (optional)
    - gender: str - Gender (max 50 chars)
    - address: str - Address (max 100 chars, optional)
    - health_insurance: str - Health insurance provider, "Entidad" (max 50 chars)
    - doctor: ForeignKey - Assigned Ophthalmologist (optional)
    """

    FILLABLE = ['name', 'last_name', 'identification', 'email', 'phone', 'age', 'date_of_birth',
                'gender', 'address', 'health_insurance', 'doctor']

    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    identification = models.CharField(max_length=50, unique=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=10, blank=True, null=True)  # TODO: support several phone numbers per patient
    age = models.IntegerField(blank=True, null=True)
    date_of_birth = models.DateField(null=True)
    gender = models.CharField(max_length=50)
    address = models.CharField(max_length=100, blank=True, null=True)
    health_insurance = models.CharField(max_length=50)
    # Known bug (CLAUDE.md §4 #11): CASCADE deletes a doctor's patients with the doctor.
    doctor = models.ForeignKey(Ophthalmologist, on_delete=models.CASCADE, null=True, blank=True)

    def full_name(self) -> str:
        return f"{self.name} {self.last_name}"

    def __str__(self) -> str:
        return f"{self.name} {self.last_name} {self.identification}"
