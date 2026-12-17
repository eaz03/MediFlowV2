from django.contrib import admin

from clinic.models import Ophthalmologist, Patient


admin.site.register(Patient)
admin.site.register(Ophthalmologist)
