from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('ophthalmologist.urls')),  # Menu, login, patients and analysis pages
    path('administrator/', include('administrator.urls')),  # Doctor and patient administration
    path('exam/', include('exam.urls')),
    path('statistics/', include('statistic.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)