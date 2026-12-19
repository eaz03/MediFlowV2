from django.db import models

from clinic.models import Patient


class Exam(models.Model):
    """
    EXAM ATTRIBUTES
    - id: int - Primary key (auto-generated)
    - patient: ForeignKey - Patient the exam belongs to
    - exam_date: date - Date the exam was taken (optional)
    - analysis_date: date - Date the analysis was saved (optional)
    - file: file - Exam PDF, stored under media/uploads/
    - result_analysis: str - The doctor's written analysis (optional)
    - is_analyzed: bool - Whether the analysis has been saved
    - is_validated: bool - Whether the uploaded data was confirmed (single upload step 2)
    - apparatus: str - Device used (max 50 chars, optional)
    - exam_type: str - Exam type / preset key (max 50 chars, optional)
    - file_hash: str - SHA-256 of the imported file, to detect re-uploads (bulk insertion; empty otherwise)
    """

    FILLABLE = ['patient', 'exam_date', 'analysis_date', 'file', 'result_analysis', 'is_analyzed',
                'is_validated', 'apparatus', 'exam_type', 'file_hash']

    id = models.AutoField(primary_key=True)
    exam_date = models.DateField(null=True, blank=True)
    analysis_date = models.DateField(null=True, blank=True)
    file = models.FileField(upload_to='uploads/')
    result_analysis = models.TextField(blank=True)
    is_analyzed = models.BooleanField(default=False)
    is_validated = models.BooleanField(default=False)
    apparatus = models.CharField(max_length=50, blank=True, null=True)
    exam_type = models.CharField(max_length=50, blank=True, null=True)
    file_hash = models.CharField(max_length=64, blank=True, default='', db_index=True)

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)

    def __str__(self) -> str:
        return f"File {self.id} - {self.exam_date}"
