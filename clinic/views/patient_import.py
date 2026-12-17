"""Import patients from the Excel programming sheet."""



from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from clinic.services.patient_import import add_excel_info


@login_required
def automated_patient_extraction(request):
    # NOTE: removed destructive global delete to prevent catastrophic data loss.
    # Previous implementation deleted all Patient and Exam records before
    # processing the uploaded batch. That is unsafe and has been removed.
    if request.method == 'POST':
        try:
            patient_list = request.FILES.get('patient_list')

            add_excel_info(patient_list)
        except Exception as e:
            return render(request, 'clinic/automated_extraction.html', {'error': "The file could not be processed. Check that it is the Excel programming sheet and try again."})

        return redirect("menu")
    else:
        return render(request, 'clinic/automated_extraction.html', {'error': ""})
