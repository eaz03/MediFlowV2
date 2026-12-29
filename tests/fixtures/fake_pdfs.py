"""
Fake exam PDFs, generated in memory with fpdf2.

The text layouts mirror what the extractors expect (CLAUDE.md §5 "Input formats"):
English labels (Name:, ID:, DOB: dd-Mon-yy, Exam Date:, Gender:) and Spanish
labels (Nombre: ... OD, ID de paciente, Fecha de nacimiento: dd/mm/yyyy, ...).
All people are fictional.
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from fpdf import FPDF

# Fictional patients used across the tests.
ANA = {
    'id': '900000001',
    'first_name': 'ANA',
    'last_name': 'FICTICIA PRUEBA',
    'dob_en': '05-Mar-80',
    'dob_es': '05/03/1980',
    'exam_en': '10-Jan-24',
    'exam_es': '10/01/2024',
}

BETO = {
    'id': '900000002',
    'first_name': 'BETO',
    'last_name': 'INVENTADO EJEMPLO',
    'dob_en': '20-Jul-65',
    'dob_es': '20/07/1965',
    'exam_en': '11-Feb-24',
    'exam_es': '11/02/2024',
}


def build_pdf(lines: list[str]) -> bytes:
    """Return a one-page PDF whose text layer contains the given lines."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font('helvetica', size=11)
    for line in lines:
        pdf.cell(text=line, new_x='LMARGIN', new_y='NEXT')
    return bytes(pdf.output())


def english_exam_pdf(patient: dict = ANA) -> bytes:
    """Exam PDF with English labels, as produced by the English-language device export."""
    return build_pdf([
        'OCT Exam Report',
        f"Name: {patient['last_name']}, {patient['first_name']}",
        f"ID: {patient['id']}",
        f"DOB: {patient['dob_en']}",
        f"Exam Date: {patient['exam_en']}",
        'Gender: Female',
    ])


def spanish_exam_pdf(patient: dict = ANA) -> bytes:
    """Exam PDF with Spanish labels, as produced by the Spanish-language device export."""
    return build_pdf([
        'Informe de examen OCT',
        f"Nombre: {patient['last_name']}, {patient['first_name']} OD",
        f"ID de paciente {patient['id']}",
        f"Fecha de nacimiento: {patient['dob_es']}",
        f"Fecha de examen: {patient['exam_es']}",
        'Sexo: Femenino',
    ])


# Cirrus exports (the clinic's device). Dates are month-first; Carla's exam is on 4 September.
CARLA = {
    'id': '900000003',
    'first_name': 'CARLA MARIA DEL ROSARIO',
    'last_name': 'SUPUESTA MODELO',
}
CARLA_FILENAME = ('SUPUESTA MODELO_CARLA MARIA DEL ROSARIO__900000003_19580728_Female_'
                  'Macular Cube 512x128_20260904135743_OU_Ganglion Cell OU Analysis_20260906140107.pdf')
CARLA_SHORT_FILENAME = ('SUPUESTA MODELO_CARLA MARIA DEL ROSARIO__900000003_OU_'
                        'Macular Thickness OU Analysis_20260906140016.pdf')

CIRRUS_DETAILS = [
    'ID: 900000003 Exam Date: 9/4/2026 9/4/2026 CZMI',
    'DOB: 7/28/1958 Exam Time: 1:57 PM 1:58 PM',
    'Gender: Female Serial Number: 5000-12345 5000-12345',
]


def cirrus_exam_pdf(details: list[str] = CIRRUS_DETAILS) -> bytes:
    """Cirrus layout with the name on the label's line."""
    return build_pdf(['Name: SUPUESTA MODELO, CARLA MARIA DEL ROSARIO OD OS', *details])


def cirrus_long_name_pdf() -> bytes:
    """Cirrus layout with a long name printed above and below its label."""
    return build_pdf(['SUPUESTA MODELO, CARLA MARIA DEL', 'Name: OD OS', 'ROSARIO', *CIRRUS_DETAILS])


def cirrus_wellness_pdf(name: str = 'SUPUESTA MODELO, CARLA MARIA DEL ROSARIO') -> bytes:
    """Cirrus "Wellness Exam" page: no name, exam date or gender labels."""
    return build_pdf([
        'ID:900000003',
        'Wellness Exam',
        f'{name} DOB:7/28/1958',
        'SS: 10/10 9/4/2026 1:58 PM Macular Cube 512x128 9/4/2026 1:58 PM SS: 9/10 CZMI',
    ])


def no_id_exam_pdf(patient: dict = ANA) -> bytes:
    """English exam PDF without the patient ID line."""
    return build_pdf([
        'OCT Exam Report',
        f"Name: {patient['last_name']}, {patient['first_name']}",
        f"DOB: {patient['dob_en']}",
        f"Exam Date: {patient['exam_en']}",
    ])


def no_text_pdf() -> bytes:
    """A PDF with only a drawn shape and no text layer, like an unprocessed scan."""
    pdf = FPDF()
    pdf.add_page()
    pdf.rect(20, 20, 100, 60, style='F')
    return bytes(pdf.output())


def corrupt_pdf() -> bytes:
    """Bytes that are not a PDF at all."""
    return b'this is not a pdf file'


def as_upload(content: bytes, name: str = 'exam.pdf') -> SimpleUploadedFile:
    """Wrap bytes as an uploaded file, the way a browser form would send it."""
    return SimpleUploadedFile(name, content, content_type='application/pdf')
