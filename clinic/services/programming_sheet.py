"""
Reads the Excel "programming" sheet: one row per scheduled patient.

A bad row never stops the others: it becomes a problem record
{item, stage, error, hint} (CLAUDE.md, error handling contract).
Only a file that can't be read at all raises ProgrammingSheetError.
"""

import io
import logging
import math
import unicodedata

import pandas as pd

from clinic.services.programming_sheet_error import ProgrammingSheetError
from clinic.services.sheet_row import SheetRow
from clinic.utils.identification import normalize_identification

logger = logging.getLogger(__name__)

# Normalized header -> SheetRow field. Headers are compared without accents or case.
COLUMNS = {
    'identificacion': 'identification',
    'nombre del paciente': 'full_name',
    'edad': 'age',
    'entidad': 'health_insurance',
}
REQUIRED = ('identificacion', 'nombre del paciente')
HEADER_SEARCH_ROWS = 15  # the header may sit below a title block


def read_programming_sheet(file) -> tuple[dict[str, SheetRow], list[dict]]:
    """
    Parse the sheet. Returns ({identification: SheetRow}, problems).

    Duplicate IDs keep the first row. Raises ProgrammingSheetError if the file
    can't be opened or has no "Identificación" / "Nombre del paciente" header.
    """
    table = _load_table(file)
    header_index, columns = _find_header(table)

    rows: dict[str, SheetRow] = {}
    problems: list[dict] = []
    for index in range(header_index + 1, len(table)):
        values = table.iloc[index]
        if all(_is_blank(value) for value in values):
            continue
        row_number = index + 1  # Excel numbering
        cells = {field: values.iloc[position] for field, position in columns.items()}
        try:
            row = _parse_row(row_number, cells)
        except ValueError as error:
            message, hint = (error.args + ('',))[:2]  # raised as ValueError(message, hint)
            problems.append(_problem(row_number, message, hint))
            continue
        if row.identification in rows:
            first = rows[row.identification].row_number
            problems.append(_problem(row_number, f'ID {row.identification} already appears in row {first}',
                                     f'Row {first} is used; remove the duplicate if it is a mistake.'))
            continue
        rows[row.identification] = row

    logger.info('Programming sheet: %d patient row(s), %d problem(s)', len(rows), len(problems))
    return rows, problems


def _load_table(file) -> pd.DataFrame:
    name = (getattr(file, 'name', '') or '').lower()
    if name.endswith('.xls'):
        raise ProgrammingSheetError('Old .xls files are not supported.',
                                    'Open it in Excel and save it as .xlsx, then select it again.')
    content = file.read()
    try:
        if name.endswith('.csv'):
            return pd.read_csv(io.BytesIO(content), header=None, dtype=object, encoding_errors='replace')
        return pd.read_excel(io.BytesIO(content), header=None, dtype=object)
    except Exception as error:
        logger.warning('Programming sheet could not be opened: %s', error)
        raise ProgrammingSheetError('The file could not be opened as a spreadsheet.',
                                    'Check that it is the Excel programming sheet (.xlsx).') from error


def _find_header(table: pd.DataFrame) -> tuple[int, dict[str, int]]:
    """Locate the header row and map each known column to its position."""
    for index in range(min(HEADER_SEARCH_ROWS, len(table))):
        headers = [_normalize_header(value) for value in table.iloc[index]]
        if all(required in headers for required in REQUIRED):
            return index, {field: headers.index(header) for header, field in COLUMNS.items() if header in headers}
    raise ProgrammingSheetError(
        'No header row with "Identificación" and "Nombre del paciente" was found.',
        'Use the clinic programming sheet; its columns are Identificación, Nombre del paciente, Edad, Entidad.',
    )


def _parse_row(row_number: int, cells: dict) -> SheetRow:
    raw_id = cells.get('identification')
    identification = normalize_identification(raw_id)
    if not identification:
        shown = '' if _is_blank(raw_id) else f' ("{raw_id}")'
        raise ValueError(f'No ID number{shown}', 'Fill in Identificación, for example "CC - 1234567".')

    full_name = '' if _is_blank(cells.get('full_name')) else ' '.join(str(cells['full_name']).split())
    if not full_name:
        raise ValueError(f'ID {identification} has no patient name', 'Fill in Nombre del paciente.')

    return SheetRow(
        row_number=row_number,
        identification=identification,
        full_name=full_name,
        age=_parse_age(cells.get('age')),
        health_insurance='' if _is_blank(cells.get('health_insurance')) else str(cells['health_insurance']).strip(),
    )


def _parse_age(value: object) -> int | None:
    if _is_blank(value):
        return None
    try:
        age = int(float(str(value).strip()))
    except ValueError:
        return None
    return age if 0 <= age < 130 else None


def _normalize_header(value: object) -> str:
    if _is_blank(value):
        return ''
    plain = unicodedata.normalize('NFKD', str(value)).encode('ascii', 'ignore').decode()
    return ' '.join(plain.lower().split())


def _is_blank(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return str(value).strip() == ''


def _problem(row_number: int, error: str, hint: str) -> dict:
    return {'item': f'Row {row_number}', 'stage': 'sheet', 'error': error, 'hint': hint}
