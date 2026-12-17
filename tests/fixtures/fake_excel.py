"""
Fake Excel "programming" sheets, generated in memory with openpyxl.

Columns mirror the clinic's sheet: Identificación ("<type> - <number>"),
Nombre del paciente, Edad, Entidad. All people are fictional.
"""

import io

from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook

from tests.fixtures.fake_pdfs import ANA, BETO

HEADERS = ['Identificación', 'Nombre del paciente', 'Edad', 'Entidad']

XLSX_CONTENT_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def build_sheet(rows: list[list]) -> bytes:
    """Return an .xlsx file with the standard headers and the given rows."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def valid_rows() -> list[list]:
    """One well-formed row per fictional patient."""
    return [
        [f"CC - {ANA['id']}", f"{ANA['first_name']} {ANA['last_name']}", 44, 'EPS Ficticia'],
        [f"CC - {BETO['id']}", f"{BETO['first_name']} {BETO['last_name']}", 59, 'EPS Ejemplo'],
    ]


def valid_sheet() -> bytes:
    """Sheet where every row has the expected format."""
    return build_sheet(valid_rows())


def sheet_with_malformed_row() -> bytes:
    """Valid rows plus one whose ID has no '<type> - ' prefix."""
    return build_sheet(valid_rows() + [['900000003', 'CARLA SIN GUION', 30, 'EPS Ficticia']])


def as_upload(content: bytes, name: str = 'programacion.xlsx') -> SimpleUploadedFile:
    """Wrap bytes as an uploaded spreadsheet."""
    return SimpleUploadedFile(name, content, content_type=XLSX_CONTENT_TYPE)
