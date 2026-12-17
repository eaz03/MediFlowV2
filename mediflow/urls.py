from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('dashboard.urls')),  # menu, about, tutorial, statistics
    path('', include('accounts.urls')),   # login, register, logout, user creation
    path('', include('clinic.urls')),     # patients, doctors, admin panel
    path('', include('exams.urls')),      # upload, bulk insertion, analysis, download
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
