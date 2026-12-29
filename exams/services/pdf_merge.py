"""PDF merging."""

import io

import PyPDF2


def merge_pdfs(contents: list[bytes]) -> bytes:
    """Concatenate PDF files, in the given order, into one PDF."""
    merger = PyPDF2.PdfMerger()
    for content in contents:
        merger.append(io.BytesIO(content))
    output = io.BytesIO()
    merger.write(output)
    merger.close()
    return output.getvalue()
