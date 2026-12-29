"""
Bulk insertion (G10, FR-14): imports ONE patient folder per call.

The patient is identified by the ID printed in the PDFs, never by the folder name.
The folder name and the Excel programming sheet are only cross-checks: a mismatch
becomes a warning, not a failure. Each call returns a result record:

    {folder, files, status: 'saved' | 'skipped' | 'failed', warnings: [...],
     stage, error, hint,                      # when failed
     patient_id, exam_id, patient_created,    # when saved
     message}                                 # when skipped

Rules (CLAUDE.md best practices):
- PDFs with different patient IDs are never merged: the folder fails.
- An existing exam is never overwritten. Re-importing the same PDFs is skipped
  (matched by file_hash); a different file for the same patient and date becomes a
  new exam with a warning.
- Existing patient data is only completed, never replaced (except health insurance,
  which the current programming sheet updates).
"""

import hashlib
import logging
import re
from collections import Counter

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from clinic.models import Patient
from clinic.services.sheet_row import SheetRow
from clinic.utils.calculate_age import calculate_age
from clinic.utils.names import names_match
from exams.models import Exam
from exams.services.folder_import_error import FolderImportError
from exams.services.pdf_merge import merge_pdfs
from exams.services.regex_text_extractor import RegexTextExtractor

logger = logging.getLogger(__name__)

# Fields read from each PDF, and how they are named in warnings.
FIELDS = {'name': 'first name', 'last_name': 'last name', 'birthdate': 'date of birth',
          'exam_date': 'exam date', 'gender': 'gender'}


def import_patient_folder(folder: str, files: list[UploadedFile], sheet_rows: dict[str, SheetRow]) -> dict:
    """Import one folder's PDFs as one merged exam. Never raises: failures are in the result."""
    result = {'folder': folder, 'files': len(files), 'warnings': []}
    warnings = result['warnings']
    stage = 'read'
    try:
        readings = _read_pdfs(files, warnings)
        stage = 'identify'
        info = _identify_patient(readings, warnings)
        sheet_row = sheet_rows.get(info['id'])
        _cross_check(folder, info, sheet_row, warnings)
        stage = 'merge'
        merged = _merge(readings)
        stage = 'save'
        result.update(_save(folder, info, sheet_row, merged, warnings))
    except FolderImportError as error:
        result.update(status='failed', stage=error.stage, error=str(error), hint=error.hint)
    except Exception as error:  # unexpected: keep the batch going, but log the traceback
        logger.exception('Bulk insertion: folder %r failed unexpectedly at %s', folder, stage)
        result.update(status='failed', stage=stage, error=str(error) or error.__class__.__name__,
                      hint='Unexpected error; details are in logs/mediflow.log.')

    logger.info('Bulk insertion: folder %r -> %s%s', folder, result['status'],
                f" ({result['error']})" if result['status'] == 'failed' else '')
    return result


# ---------- steps ----------

def _read_pdfs(files: list[UploadedFile], warnings: list[str]) -> list[dict]:
    """Read every PDF: [{name, content, data}]. A damaged PDF fails the folder."""
    extractor = RegexTextExtractor()
    readings = []
    for file in files:
        if not file.name.lower().endswith('.pdf'):
            warnings.append(f'{file.name} is not a PDF and was ignored.')
            continue
        content = file.read()
        try:
            data = extractor.extract(content, file.name)
        except Exception as error:
            logger.warning('Bulk insertion: %s could not be read: %s', file.name, error)
            raise FolderImportError('read', f'{file.name} could not be read as a PDF',
                                    'Open it to check it is not damaged; re-export it or remove it from the folder.')
        warnings.extend(data['warnings'])
        readings.append({'name': file.name, 'content': content, 'data': data})
    if not readings:
        raise FolderImportError('read', 'The folder has no PDF files', 'Add the exam PDFs to this folder.')
    return readings


def _identify_patient(readings: list[dict], warnings: list[str]) -> dict:
    """Combine what the PDFs say. Exactly one patient ID is required."""
    ids: dict[str, list[str]] = {}
    for reading in readings:
        if reading['data'].get('id'):
            ids.setdefault(reading['data']['id'], []).append(reading['name'])

    if not ids:
        raise FolderImportError(
            'identify', 'No patient ID was found in the PDFs',
            'They may be scans without a text layer (OCR is not supported yet) or a different layout. '
            'Upload this exam with the single upload instead.')
    if len(ids) > 1:
        listing = '; '.join(f"ID {patient_id} in {', '.join(names)}" for patient_id, names in ids.items())
        raise FolderImportError('identify', f'The PDFs belong to different patients ({listing})',
                                "Put each patient's PDFs in their own folder.")

    info = {'id': next(iter(ids))}
    for field, label in FIELDS.items():
        info[field] = _agreed_value(readings, field, label, warnings)
    if not info['exam_date']:
        warnings.append('No exam date was found in the PDFs; the exam was saved without one.')
    return info


def _agreed_value(readings: list[dict], field: str, label: str, warnings: list[str]):
    """The most common non-empty value; warn when the PDFs disagree."""
    values = [(reading['data'].get(field), reading['name']) for reading in readings if reading['data'].get(field)]
    if not values:
        return None
    counts = Counter(value for value, _ in values)
    chosen = counts.most_common(1)[0][0]
    if len(counts) > 1:
        listing = '; '.join(f'{value} in {name}' for value, name in values)
        warnings.append(f'The PDFs disagree on the {label} ({listing}); {chosen} was used.')
    return chosen


def _cross_check(folder: str, info: dict, sheet_row: SheetRow | None, warnings: list[str]) -> None:
    """Compare the PDF's name with the folder name and the programming sheet."""
    pdf_name = ' '.join(part for part in (info['name'], info['last_name']) if part)
    if pdf_name and not names_match(folder, pdf_name):
        warnings.append(f'The folder name "{folder}" does not match the name in the PDFs ("{pdf_name}").')
    if sheet_row is None:
        warnings.append(f"ID {info['id']} is not in the programming sheet, so no health insurance was set.")
    elif not names_match(sheet_row.full_name, pdf_name or folder):
        warnings.append(f'The programming sheet (row {sheet_row.row_number}) names this ID '
                        f'"{sheet_row.full_name}", but the PDFs say "{pdf_name}".')


def _merge(readings: list[dict]) -> bytes:
    try:
        return merge_pdfs([reading['content'] for reading in readings])
    except Exception as error:
        logger.warning('Bulk insertion: merge failed: %s', error)
        raise FolderImportError('merge', 'The PDFs could not be merged into one file',
                                'One of them may be damaged or password-protected; open each one to check.')


def _save(folder: str, info: dict, sheet_row: SheetRow | None, merged: bytes, warnings: list[str]) -> dict:
    """Create the exam (and the patient if new). The stored file is removed if saving fails."""
    file_hash = hashlib.sha256(merged).hexdigest()
    duplicate = Exam.objects.filter(file_hash=file_hash).select_related('patient').first()
    if duplicate:
        return {'status': 'skipped', 'patient_id': duplicate.patient.identification, 'exam_id': duplicate.id,
                'message': f'Already imported as exam #{duplicate.id}; nothing was changed.'}

    stored_name = None
    try:
        with transaction.atomic():
            patient, created = _upsert_patient(info, sheet_row, warnings)
            if info['exam_date'] and Exam.objects.filter(patient=patient, exam_date=info['exam_date']).exists():
                warnings.append(f"This patient already has an exam on {info['exam_date']}; "
                                'this one was saved as a separate exam.')
            exam = Exam(patient=patient, exam_date=info['exam_date'], is_validated=True, file_hash=file_hash)
            exam.file.save(_exam_filename(info, folder), ContentFile(merged), save=False)
            stored_name = exam.file.name
            exam.save()
    except Exception:
        if stored_name:
            exam.file.storage.delete(stored_name)
        raise
    return {'status': 'saved', 'patient_id': patient.identification, 'exam_id': exam.id, 'patient_created': created}


def _upsert_patient(info: dict, sheet_row: SheetRow | None, warnings: list[str]) -> tuple[Patient, bool]:
    """Find the patient by ID, or create it. Existing data is only completed, never replaced."""
    birthdate = info['birthdate']
    age = calculate_age(birthdate) if birthdate else (sheet_row.age if sheet_row else None)
    insurance = sheet_row.health_insurance if sheet_row else ''

    patient = Patient.objects.filter(identification=info['id']).first()
    if patient is None:
        patient = Patient.objects.create(
            identification=info['id'],
            name=info['name'] or (sheet_row.full_name if sheet_row else ''),
            last_name=info['last_name'] or '',
            date_of_birth=birthdate,
            age=age,
            gender=info['gender'] or '',
            health_insurance=insurance,
        )
        return patient, True

    pdf_name = ' '.join(part for part in (info['name'], info['last_name']) if part)
    if pdf_name and not names_match(patient.full_name(), pdf_name):
        warnings.append(f'The existing patient record says "{patient.full_name()}" but the PDFs say '
                        f'"{pdf_name}"; the record was kept as it is.')
    for field, value in (('name', info['name']), ('last_name', info['last_name']),
                         ('date_of_birth', birthdate), ('age', age), ('gender', info['gender'])):
        if value and not getattr(patient, field):
            setattr(patient, field, value)
    if insurance:
        patient.health_insurance = insurance
    patient.save()
    return patient, False


def _exam_filename(info: dict, folder: str) -> str:
    """"<Name>_<Last_name>_<YYYY-MM-DD>.pdf"; storage adds a suffix if the name is taken."""
    date = info['exam_date'].strftime('%Y-%m-%d') if info['exam_date'] else 'no-date'
    person = ' '.join(part for part in (info['name'], info['last_name']) if part) or folder.split('/')[-1]
    return re.sub(r'[\\/:*?"<>|\s]+', '_', f'{person}_{date}.pdf')
