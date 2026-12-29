from django.urls import path

from dashboard import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.menu, name='menu'),
    path('about/', views.about, name='about'),
    path('tutorial/', views.tutorial, name='tutorial'),
    path('statistics/', views.visualize_statistics, name='statistics'),
]
