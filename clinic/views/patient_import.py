"""Import patients from the Excel programming sheet."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from clinic.services.patient_import import add_excel_info
from clinic.services.programming_sheet_error import ProgrammingSheetError


@login_required
def automated_patient_extraction(request):
    context = {'error': '', 'result': None}
    if request.method == 'POST':
        sheet = request.FILES.get('patient_list')
        if sheet is None:
            context['error'] = 'Select the Excel programming sheet first.'
        else:
            try:
                context['result'] = add_excel_info(sheet)
            except ProgrammingSheetError as error:
                context['error'] = f'{error} {error.hint}'
    return render(request, 'clinic/automated_extraction.html', context)
