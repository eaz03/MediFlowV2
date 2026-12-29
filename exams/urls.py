from django.urls import path

from exams import views

app_name = 'exams'

urlpatterns = [
    path('exams/new/', views.new_exam, name='upload'),
    path('exams/next/', views.next_exam, name='next_exam'),
    path('exams/bulk-insertion/', views.bulk_insertion, name='bulk_insertion'),
    path('exams/bulk-insertion/sheet/', views.bulk_insertion_sheet, name='bulk_insertion_sheet'),
    path('exams/bulk-insertion/folder/', views.bulk_insertion_folder, name='bulk_insertion_folder'),
    path('exams/<int:pk>/analysis/', views.view_pdf, name='analysis'),
    path('exams/<int:pk>/download/', views.download, name='download'),
]
