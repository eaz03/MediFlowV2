from django.urls import path

from exams import views


# Paths and names are unchanged from before R1; R8 reorganizes them.
urlpatterns = [
    path('exam/new-exam/', views.new_exam, name='new_exam'),
    path('exam/bulk-insertion', views.bulk_insertion, name='bulk_insertion'),
    path('exam/download/<int:path>', views.download, name='download'),
    path('edit/<int:pk>/', views.view_pdf, name='view_pdf'),
    path('next_exam/', views.next_exam, name='next_exam'),
]
