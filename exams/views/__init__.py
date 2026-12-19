"""Exam views."""
from .upload import new_exam
from .bulk_insertion import bulk_insertion, bulk_insertion_folder, bulk_insertion_sheet
from .analysis import next_exam, view_pdf
from .download import download

__all__ = ['new_exam', 'bulk_insertion', 'bulk_insertion_folder', 'bulk_insertion_sheet', 'next_exam', 'view_pdf', 'download']
