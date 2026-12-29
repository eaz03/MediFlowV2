"""
The one extractor for exam PDFs, used by single and bulk upload.

Reads the text of the first page (layouts in CLAUDE.md §5 "Input formats"), then uses the
exported file name to fill gaps, settle day/month order and warn about contradictions.
"""

import datetime
import io
import re
from typing import Any

import pdfplumber

from clinic.utils.names import name_words, names_match
from exams.services.extractor_strategy import ExtractorStrategy
from exams.utils import format_person_name, parse_exam_filename

DATE = r'(\d{1,2}-[A-Za-z]{3}-\d{2,4}|\d{1,2}/\d{1,2}/\d{4})'
SPANISH_LABELS = re.compile(r'ID de paciente|Nombre:|Fecha de|Sexo:|Género')

ID = re.compile(r'\bID(?: de paciente)?:?[ \t]*(\d+)')
GENDER = re.compile(r'(?:\bGender:|\bSexo:|\bGénero:?)[ \t]*(\w+)')
BIRTHDATE = re.compile(r'(?:\bDOB:?|\bFecha de nacimiento:)[ \t]*' + DATE)
EXAM_DATE = re.compile(r'(?:\bExam Date:|\bFecha de examen:)[ \t]*' + DATE)
SCAN_TIME = re.compile(DATE + r'[ \t]+\d{1,2}:\d{2}')  # "Wellness Exam": date and time, no label

LETTERS = r"[^\W\d_]"
NAME_TEXT = re.compile(rf"(?:{LETTERS}|[ ,.'-])+")
NAME_LABEL = re.compile(r'\b(?:Name|Nombre):(.*)')
# What can follow the name on its own line.
AFTER_NAME = re.compile(r'(?:^|\s+)(?:OD|OS|OU|ID|DOB|Exam Date|Gender|Fecha de|Sexo|Género|Paciente)\b.*')
# Layouts without a name label: "LAST, FIRST DOB:..." and "LAST, FIRST Paciente".
UNLABELLED_NAME = re.compile(rf"^((?:{LETTERS}|[ '-])+,(?:{LETTERS}|[ .…'-])+?)\s+(?:DOB\b|Paciente\b)", re.MULTILINE)


class RegexTextExtractor(ExtractorStrategy):
    """Regex extraction for the English and Spanish layouts."""

    def extract(self, file_content: bytes, filename: str = '') -> dict[str, Any]:
        """See ExtractorStrategy.extract. Raises if the content is not a readable PDF."""
        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            text = pdf.pages[0].extract_text() or ''  # empty for scans without a text layer
        data = self._read_text(text)
        data['warnings'] = self._apply_filename(data, filename)
        return data

    # ---------- text ----------

    def _read_text(self, text: str) -> dict[str, Any]:
        day_first = bool(SPANISH_LABELS.search(text))
        exam_date = EXAM_DATE.search(text)
        if not exam_date and 'Wellness Exam' in text:
            exam_date = SCAN_TIME.search(text)
        last_name, name = self._read_name(text)
        gender = GENDER.search(text)
        patient_id = ID.search(text)
        birthdate = self._parse_date(BIRTHDATE.search(text), day_first)
        if birthdate and birthdate > datetime.date.today():  # "20-Jul-65" is parsed as 2065
            birthdate = self._with_year(birthdate, birthdate.year - 100)
        return {
            'id': patient_id[1] if patient_id else '',
            'name': name,
            'last_name': last_name,
            'birthdate': birthdate,
            'exam_date': self._parse_date(exam_date, day_first),
            'gender': gender[1].capitalize() if gender else '',
        }

    def _read_name(self, text: str) -> tuple[str, str]:
        """(last name, first name), or two empty strings."""
        full_name = self._labelled_name(text)
        if not full_name:
            match = UNLABELLED_NAME.search(text)
            full_name = match[1] if match else ''
        if ',' not in full_name or '...' in full_name or '…' in full_name:  # cut off by the device
            return '', ''
        last_name, name = full_name.split(',', 1)
        return format_person_name(last_name), format_person_name(name)

    def _labelled_name(self, text: str) -> str:
        """
        The "Name:" value. A name too long for its space is printed over several lines, with
        the label beside the middle one:  "LAST LAST, FIRST" / "Name: OD OS" / "SECOND".
        """
        lines = text.split('\n')
        for index, line in enumerate(lines):
            match = NAME_LABEL.search(line)
            if not match:
                continue
            value = AFTER_NAME.sub('', match[1]).strip()
            if ',' in value:
                return value
            around = [lines[index - 1] if index else '', value, *lines[index + 1:index + 2]]
            return ' '.join(part.strip() for part in around if NAME_TEXT.fullmatch(part))
        return ''

    def _parse_date(self, match: re.Match | None, day_first: bool) -> datetime.date | None:
        """Slashed dates are day-first on Spanish exams and month-first on English ones."""
        if not match:
            return None
        slashed = ['%d/%m/%Y', '%m/%d/%Y'] if day_first else ['%m/%d/%Y', '%d/%m/%Y']
        for date_format in ['%d-%b-%y', '%d-%b-%Y', *slashed]:
            try:
                return datetime.datetime.strptime(match[1], date_format).date()
            except ValueError:
                continue
        return None

    @staticmethod
    def _with_year(date: datetime.date, year: int) -> datetime.date | None:
        try:
            return date.replace(year=year)
        except ValueError:  # 29 February
            return None

    # ---------- file name ----------

    def _apply_filename(self, data: dict[str, Any], filename: str) -> list[str]:
        """
        Complete `data` from the file name and return warnings. The printed text wins a
        contradiction. The ID decides whose exam this is, so it never comes from the file name.
        """
        from_name = parse_exam_filename(filename)
        if not from_name or not data['id']:
            return []
        if from_name['id'] != data['id']:
            return [f"{filename}: the file name has ID {from_name['id']} but the PDF says {data['id']}; "
                    'the PDF was used.']

        warnings = []
        for field, label in (('birthdate', 'date of birth'), ('exam_date', 'exam date')):
            printed, named = data[field], from_name[field]
            if not named or printed == named:
                continue
            if not printed or (printed.year, printed.month, printed.day) == (named.year, named.day, named.month):
                data[field] = named  # missing, or day and month read in the wrong order
            else:
                warnings.append(f'{filename}: the file name has {label} {named} but the PDF says {printed}; '
                                'the PDF was used.')

        printed_name = f"{data['name']} {data['last_name']}"
        named_name = f"{from_name['name']} {from_name['last_name']}"
        if name_words(printed_name) < name_words(named_name):  # missing or incomplete in the PDF
            data['name'], data['last_name'] = from_name['name'], from_name['last_name']
        elif not names_match(printed_name, named_name):
            warnings.append(f'{filename}: the file name says "{named_name}" but the PDF says "{printed_name}"; '
                            'the PDF was used.')
        data['gender'] = data['gender'] or from_name['gender']
        return warnings
