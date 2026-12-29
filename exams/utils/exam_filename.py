"""
Patient data in the file names the Cirrus OCT gives its exported PDFs:

    LAST_FIRST__ID_YYYYMMDD_Gender_<scan>_<scan time>_<eye>_<report>_<report time>.pdf
    LAST_FIRST__ID_<eye>_<report>_<report time>.pdf          (some reports)

The birth date and gender are absent from the second form. Times are YYYYMMDDHHMMSS.
"""

import datetime
import re

from exams.utils.person_name import format_person_name

FILENAME = re.compile(
    r'^(?P<last_name>[^_\d]+)_(?P<name>[^_\d]+)__(?P<id>\d+)_'
    r'(?:(?P<birthdate>\d{8})_(?P<gender>[A-Za-z]+)_)?(?P<rest>.+)\.pdf$', re.IGNORECASE)
TIMESTAMP = re.compile(r'(?<!\d)(\d{8})\d{6}(?!\d)')


def parse_exam_filename(filename: str) -> dict | None:
    """The fields in an exported file name (None for the absent ones), or None if it isn't one."""
    match = FILENAME.match(filename)
    if not match:
        return None
    # With a single timestamp it is when the report was made, which can be days after the exam.
    times = TIMESTAMP.findall(match['rest'])
    return {
        'id': match['id'],
        'name': format_person_name(match['name']),
        'last_name': format_person_name(match['last_name']),
        'birthdate': _to_date(match['birthdate']),
        'exam_date': _to_date(times[0]) if len(times) > 1 else None,
        'gender': (match['gender'] or '').capitalize(),
    }


def _to_date(digits: str | None) -> datetime.date | None:
    try:
        return datetime.datetime.strptime(digits, '%Y%m%d').date() if digits else None
    except ValueError:
        return None
