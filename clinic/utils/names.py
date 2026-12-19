"""Loose person-name comparison, tolerant of accents, case, word order and particles."""

import re
import unicodedata

# Words that don't identify a person: Spanish particles and connectors.
IGNORED_WORDS = {'de', 'del', 'la', 'las', 'los', 'y', 'e'}


def name_words(text: str | None) -> set[str]:
    """Lowercase, accent-free words of a name, without particles or digits."""
    if not text:
        return set()
    plain = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    return {word for word in re.findall(r'[a-z]+', plain) if word not in IGNORED_WORDS}


def names_match(first: str | None, second: str | None) -> bool:
    """
    True when two names plausibly belong to the same person.

    Matches when every word of the shorter name appears in the longer one
    ("ANA PEREZ" vs "Perez Gomez, Ana"), or when they share at least two words.
    Returns True if either side is empty: there is nothing to contradict.
    """
    a, b = name_words(first), name_words(second)
    if not a or not b:
        return True
    shorter, longer = sorted((a, b), key=len)
    return shorter <= longer or len(a & b) >= 2
