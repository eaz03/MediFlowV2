from django.urls import path

from dashboard import views


# Paths and names are unchanged from before R1; R8 reorganizes them.
urlpatterns = [
    path('', views.menu, name='menu'),
    path('about/', views.about, name='about'),
    path('tutorial/', views.tutorial, name='tutorial'),
    path('statistics/', views.visualize_statistics, name='statistics'),
]
