"""Formatting for names printed in capitals on exams."""

PARTICLES = {'de', 'del', 'la', 'las', 'los', 'y'}


def format_person_name(text: str) -> str:
    """"ANGELA DEL SOCORRO" -> "Angela del Socorro". The first word is always capitalized."""
    words = text.lower().split()
    return ' '.join(word if index and word in PARTICLES else word.capitalize()
                    for index, word in enumerate(words))
