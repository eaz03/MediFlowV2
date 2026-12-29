from django.urls import path

from clinic import views

app_name = 'clinic'

urlpatterns = [
    path('patients/', views.view_patients, name='patient_list'),
    path('patients/new/', views.new_patient, name='new_patient'),
    path('patients/import/', views.automated_patient_extraction, name='import_patients'),
    path('patients/<int:pk>/edit/', views.edit_patient, name='edit_patient'),
    path('patients/<int:pk>/delete/', views.delete_patient, name='delete_patient'),
    path('doctors/new/', views.new_ophthalmologist, name='new_doctor'),
    path('doctors/<int:pk>/edit/', views.edit_ophthalmologist, name='edit_doctor'),
    path('doctors/<int:pk>/delete/', views.delete_ophthalmologist, name='delete_doctor'),
    path('admin-panel/', views.administrator, name='admin_panel'),
]
