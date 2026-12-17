"""Bulk insertion of patient folders plus the Excel sheet."""


import json
import logging

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render

from clinic.services.patient_import import add_excel_info
from exams.services.bulk_insertion import (
    process_folder_structure,
    save_extracted_patient,
    save_merged_exam_from_bytes,
)
from exams.services.bulk_text_extraction import concatenate_pdf_bytes, extract_multiple

logger = logging.getLogger(__name__)


@login_required
def bulk_insertion(request):
    if request.method == 'POST':
        files = request.FILES.getlist('examFolders')
        csv_file = request.FILES.get('patientCSV')
        folder_structure = request.POST.get('folderStructure')
        if not files:
            return JsonResponse({
                'status': 'error',
                'message': 'No exam files were uploaded. Select a folder with PDF files and try again.',
            }, status=400)

        if not csv_file:
            return JsonResponse({
                'status': 'error',
                'message': 'The programming spreadsheet is missing. Upload the XLS/XLSX file before submitting.',
            }, status=400)

        try:
            folder_structure = json.loads(folder_structure or '[]')
        except json.JSONDecodeError:
            return JsonResponse({
                'status': 'error',
                'message': 'The folder structure could not be read from the browser. Please select the folder again.',
            }, status=400)

        patient_folders = process_folder_structure(folder_structure, files)

        try:
            add_excel_info(csv_file)
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'The spreadsheet could not be processed: {e}',
            }, status=400)

        failed_patients = []
        processed_folders = 0
        created_records = 0

        for folder, uploaded_files in patient_folders.items():
            try:
                with transaction.atomic():
                    if not uploaded_files or any(uploaded_file is None for uploaded_file in uploaded_files):
                        raise ValueError('one or more PDFs in this folder could not be matched to the uploaded files')

                    processed_folders += 1

                    # Extract combined data from files belonging to this patient folder
                    patient_info = extract_multiple(uploaded_files)

                    if not patient_info.get('id'):
                        raise ValueError('patient ID was not detected in the PDF files')

                    merged_bytes = concatenate_pdf_bytes(uploaded_files)

                    # Save or update patient
                    success, patient = save_extracted_patient(patient_info)
                    if not success:
                        raise ValueError('patient data could not be extracted or saved')

                    # Save merged PDF to storage and create Exam
                    save_merged_exam_from_bytes(patient, patient_info, merged_bytes, folder)
                    created_records += 1
            except Exception as e:
                failed_patients.append({
                    'folder': folder,
                    'stage': 'processing',
                    'error': str(e),
                    'hint': 'Check that the folder contains only PDFs and that the first page includes the patient ID and exam date.',
                })
                continue

        if failed_patients:
            return JsonResponse({
                'status': 'partial_success',
                'redirect_url': '/',
                'summary': {
                    'processed_folders': processed_folders,
                    'created_records': created_records,
                    'failed_folders': len(failed_patients),
                },
                'failed_patients': failed_patients,
            })

        return JsonResponse({
            'status': 'success',
            'redirect_url': '/',
            'summary': {
                'processed_folders': processed_folders,
                'created_records': created_records,
                'failed_folders': 0,
            },
        })

    return render(request, 'exams/bulk_insertion.html')
