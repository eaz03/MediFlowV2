"""
Bulk insertion page and its two JSON endpoints (G10, FR-14).

The page (exams/static/exams/bulk_insertion.js) first sends the programming sheet
to `bulk_insertion_sheet`, which checks it and keeps its rows in the session under
a token. Then it sends each patient folder to `bulk_insertion_folder`, one request
per folder, so one bad folder or a slow batch never loses the rest.
"""

import logging
import uuid

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from clinic.services.programming_sheet import read_programming_sheet
from clinic.services.programming_sheet_error import ProgrammingSheetError
from clinic.services.sheet_row import SheetRow
from exams.services.bulk_insertion import import_patient_folder

logger = logging.getLogger(__name__)

SESSION_KEY = 'bulk_insertion_sheets'
SHEETS_KEPT = 3  # per session; older sheets are dropped


@login_required
def bulk_insertion(request):
    """The upload page."""
    return render(request, 'exams/bulk_insertion.html')


@login_required
@require_POST
def bulk_insertion_sheet(request):
    """Check the programming sheet and remember its rows. Bad rows are reported, not fatal."""
    sheet = request.FILES.get('sheet')
    if sheet is None:
        return _error('Select the Excel programming sheet.')
    try:
        rows, problems = read_programming_sheet(sheet)
    except ProgrammingSheetError as error:
        return _error(str(error), error.hint)

    token = uuid.uuid4().hex
    sheets = request.session.get(SESSION_KEY, {})
    sheets[token] = {patient_id: row.to_dict() for patient_id, row in rows.items()}
    request.session[SESSION_KEY] = dict(list(sheets.items())[-SHEETS_KEPT:])

    return JsonResponse({
        'status': 'ok',
        'token': token,
        'rows': [{'row': row.row_number, 'id': row.identification, 'name': row.full_name} for row in rows.values()],
        'problems': problems,
    })


@login_required
@require_POST
def bulk_insertion_folder(request):
    """Import one patient folder: the files in `pdfs`, named by `folder`."""
    stored = request.session.get(SESSION_KEY, {}).get(request.POST.get('sheet_token', ''))
    if stored is None:
        return _error('The programming sheet is no longer available.', 'Select the sheet again and retry.')
    folder = request.POST.get('folder', '').strip()
    files = request.FILES.getlist('pdfs')
    if not folder or not files:
        return _error('No folder or PDF files were received.')

    sheet_rows = {patient_id: SheetRow.from_dict(row) for patient_id, row in stored.items()}
    return JsonResponse({'status': 'ok', 'result': import_patient_folder(folder, files, sheet_rows)})


def _error(message: str, hint: str = '', status: int = 400) -> JsonResponse:
    return JsonResponse({'status': 'error', 'message': message, 'hint': hint}, status=status)
