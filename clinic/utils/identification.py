"""Normalizes national ID numbers so the PDF and the Excel sheet can be compared."""

import math
import re


def normalize_identification(value: object) -> str | None:
    """
    Return the ID's digits only, or None when there are none.

    Accepts the sheet's "<type> - <number>" form ("CC - 1.234.567"), a bare number,
    and numbers Excel stored as floats (1234567.0).
    """
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    digits = ''.join(re.findall(r'\d+', str(value)))
    return digits or None
