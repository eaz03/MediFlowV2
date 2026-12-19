"""Creates or updates patients from the Excel programming sheet (the "patient extraction" page)."""

import logging

from django.db import transaction

from clinic.models import Patient
from clinic.services.programming_sheet import read_programming_sheet

logger = logging.getLogger(__name__)


def add_excel_info(file) -> dict:
    """
    Import every valid row. Returns {'created', 'updated', 'problems'}.

    New patients get the sheet's full name in `name` (the sheet doesn't separate
    last names). Existing patients only get their health insurance and empty
    fields updated. Raises ProgrammingSheetError if the file can't be read.
    """
    rows, problems = read_programming_sheet(file)
    created = updated = 0
    for row in rows.values():
        try:
            with transaction.atomic():
                patient = Patient.objects.filter(identification=row.identification).first()
                if patient is None:
                    Patient.objects.create(name=row.full_name, last_name='', identification=row.identification,
                                           age=row.age, health_insurance=row.health_insurance)
                    created += 1
                    continue
                if row.health_insurance:
                    patient.health_insurance = row.health_insurance
                if patient.age is None and row.age is not None:
                    patient.age = row.age
                patient.save()
                updated += 1
        except Exception as error:
            logger.warning('Sheet row %d could not be saved: %s', row.row_number, error, exc_info=True)
            problems.append({'item': f'Row {row.row_number}', 'stage': 'save', 'error': str(error),
                             'hint': 'Check this row and try again.'})
    return {'created': created, 'updated': updated, 'problems': problems}
