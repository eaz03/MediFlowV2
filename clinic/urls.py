from django.urls import path

from clinic import views


# Paths and names are unchanged from before R1; R8 reorganizes them.
urlpatterns = [
    path('patient-panel', views.view_patients, name='view_patients'),
    path('new-patient/', views.new_patient, name='new_patient'),
    path('patient-extraction/', views.automated_patient_extraction, name='patient_extraction'),
    path('delete_patient/<int:patient_id>/', views.delete_patient, name='ophthalmologist_delete_patient'),
    path('administrator/', views.administrator, name='administrator'),
    path('administrator/new-ophthalmologist/', views.new_ophthalmologist, name='new_ophthalmologist'),
    path('administrator/delete-ophthalmologist/<str:medical_license>/', views.delete_ophthalmologist, name='delete_ophthalmologist'),
    path('administrator/delete-patient/<str:identification>/', views.admin_delete_patient, name='delete_patient'),
    path('administrator/edit-ophthalmologist/<str:medical_license>/', views.edit_ophthalmologist, name='edit_ophthalmologist'),
    path('administrator/edit-patient/<str:identification>/', views.edit_patient, name='edit_patient'),
]
