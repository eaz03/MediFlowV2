"""Patient and doctor views."""
from .patients import delete_patient, new_patient, view_patients
from .admin_panel import administrator, edit_patient
from .doctors import delete_ophthalmologist, edit_ophthalmologist, new_ophthalmologist
from .patient_import import automated_patient_extraction

__all__ = ['delete_patient', 'new_patient', 'view_patients', 'administrator', 'edit_patient', 'delete_ophthalmologist', 'edit_ophthalmologist', 'new_ophthalmologist', 'automated_patient_extraction']
