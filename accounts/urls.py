from django.urls import path

from accounts import views


# Paths and names are unchanged from before R1; R8 reorganizes them.
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('administrator/create-user/', views.create_user, name='create_user'),
]
