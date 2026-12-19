"""Text extraction and PDF merging used by bulk insertion. Extraction duplicates RegexTextExtractor; R5 merges them."""


import datetime
import io
import re

import pdfplumber
import PyPDF2


def text_extraction(file_content):
    with pdfplumber.open(io.BytesIO(file_content)) as pdf:
        first_page = pdf.pages[0]
        text = first_page.extract_text() or ''  # pages without a text layer (scans)

        id = re.search("(?:(?<=ID:)|(?<=ID de paciente))\\s?[0-9]+", text)
        name = re.search("(?<=Name:)\\s?.* .*, \\w+|(?<=Nombre:)\\s?.* .*, .*?(?=OD|OS)|([A-Za-záéíóúüñ ]+),\\s+([A-Za-záéíóúüñ ]+)(?=\\s+Paciente)", text)
        birthdate = re.search("(?<=DOB:)\\s?..-...-..|(?<=Fecha de nacimiento:)\\s?[0-9]{1,2}/[0-9]{2}/[0-9]{4}|(?<=DOB)\\s?[0-9]{1,2}/[0-9]{2}/[0-9]{4}", text)
        exam_date = re.search("(?<=Exam Date:)\\s?..-...-..|(?<=Fecha de examen:)\\s?[0-9]{1,2}/[0-9]{2}/[0-9]{4}", text)
        gender = re.search("(?<=Gender:)\\s?\\w+|(?<=Sexo:)\\s?\\w+|(?<=Género)\\s?\\w+", text)
        name = name.group().strip() if name else '' 
        id = id.group().strip() if id else ''
        birthdate = birthdate.group().strip() if birthdate else ''
        exam_date = exam_date.group().strip() if exam_date else ''
        gender = gender.group().strip().capitalize() if gender else ''

        try:
            birthdate = datetime.datetime.strptime(birthdate, '%d-%b-%y').date() if birthdate else ''
            exam_date = datetime.datetime.strptime(exam_date, '%d-%b-%y').date() if exam_date else ''
        except: 
            try:
                birthdate = datetime.datetime.strptime(birthdate, '%d/%m/%Y').date() if birthdate else ''
                exam_date = datetime.datetime.strptime(exam_date, '%d/%m/%Y').date() if exam_date else ''
            except:
                birthdate = ''
                exam_date = ''

        try:
            last_name = name.split(", ")[0].strip().capitalize() if name else ''
            last_name = ' '.join(word.capitalize() for word in last_name.split())

            name = name.split(", ")[1].strip().capitalize() if name else ''
            name = ' '.join(word.capitalize() for word in name.split() if word != 'de' or word != 'la' or word != 'del')
        except:
            last_name = ''
            name = name

        return {
            "id": id,
            "name": name,
            "last_name": last_name,
            "birthdate": birthdate,
            "exam_date": exam_date,
            "gender": gender
        }


def merge_pdfs(contents: list[bytes]) -> bytes:
    """Concatenate PDF files, in the given order, into one PDF."""
    merger = PyPDF2.PdfMerger()
    for content in contents:
        merger.append(io.BytesIO(content))
    output = io.BytesIO()
    merger.write(output)
    merger.close()
    return output.getvalue()
