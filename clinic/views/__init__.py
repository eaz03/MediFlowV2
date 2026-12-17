"""Patient and doctor views."""
from .patients import delete_patient, new_patient, view_patients
from .admin_panel import administrator, admin_delete_patient, edit_patient
from .doctors import delete_ophthalmologist, edit_ophthalmologist, new_ophthalmologist
from .patient_import import automated_patient_extraction

__all__ = ['delete_patient', 'new_patient', 'view_patients', 'administrator', 'admin_delete_patient', 'edit_patient', 'delete_ophthalmologist', 'edit_ophthalmologist', 'new_ophthalmologist', 'automated_patient_extraction']
