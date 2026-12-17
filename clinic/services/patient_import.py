"""Creates or updates patients from the Excel programming sheet."""


import io

import pandas as pd

from clinic.models import Patient


def add_excel_info(file_content):
    df = pd.read_excel(io.BytesIO(file_content.read()))
    df.columns = df.columns.str.strip()
    for index, row in df.iterrows():

        identification=row['Identificación'].split('-')[1].strip()
        health_insurance=row['Entidad'].strip()
        
        existing_patient = Patient.objects.filter(identification=identification).exists()

        if not existing_patient:
            name=row['Nombre del paciente']
            print(name)
            print(name.strip("()").split(" "))
            last_name=""
            age=row['Edad']
            patient = Patient(name=name, last_name=last_name, identification=identification, age=age, health_insurance=health_insurance)
            patient.save()
        else:
            patient = Patient.objects.filter(identification=identification).first()
            patient.health_insurance = health_insurance
            patient.save()
