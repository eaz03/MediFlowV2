from django.db import models


class Ophthalmologist(models.Model):
    """
    OPHTHALMOLOGIST ATTRIBUTES
    - id: int - Primary key (auto-generated)
    - name: str - First name (max 50 chars)
    - last_name: str - Last name (max 50 chars)
    - email: str - Contact email
    - medical_license: str - Medical license number (unique, max 50 chars)
    - specialty: str - Medical specialty (max 50 chars)
    """

    FILLABLE = ['name', 'last_name', 'email', 'medical_license', 'specialty']

    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField()
    medical_license = models.CharField(max_length=50, unique=True)
    specialty = models.CharField(max_length=50)

    def __str__(self) -> str:
        return f"{self.name} {self.last_name}"
