"""Rows of the patient list: one per exam, plus one per patient without exams."""

from itertools import groupby

from django.core.paginator import Page, Paginator
from django.db.models import F, QuerySet

from clinic.models import Patient
from exams.models import Exam

ROWS_PER_PAGE = 10


def paginate_patient_exams(patients: QuerySet[Patient], page_number: str | None) -> tuple[Page, list[dict]]:
    """
    Paginate by row, so a patient with many exams spreads over several pages.

    Returns the page (for the page links) and its rows grouped by patient:
    [{'patient': Patient, 'exams': [Exam, ...]}], with no exams for patients that have none.
    """
    # LEFT JOIN on exams: patients without exams give one row whose exam id is None.
    rows = patients.order_by(
        'last_name', 'name', 'id', F('exam__exam_date').desc(nulls_last=True), '-exam__id',
    ).values_list('id', 'exam__id')
    page = Paginator(rows, ROWS_PER_PAGE).get_page(page_number)

    page_rows = list(page.object_list)
    patients_by_id = Patient.objects.select_related('doctor').in_bulk({patient_id for patient_id, _ in page_rows})
    exams_by_id = Exam.objects.in_bulk({exam_id for _, exam_id in page_rows if exam_id})

    groups = [
        {
            'patient': patients_by_id[patient_id],
            'exams': [exams_by_id[exam_id] for _, exam_id in patient_rows if exam_id],
        }
        for patient_id, patient_rows in groupby(page_rows, key=lambda row: row[0])
    ]
    return page, groups
