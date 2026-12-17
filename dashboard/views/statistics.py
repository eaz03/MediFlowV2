"""Statistics page."""



from django.shortcuts import render

from dashboard.services.charts import exams_by_date, patients_by_age, patients_by_gender, patients_by_insurance


def visualize_statistics(request):
    try:
        graphAges = patients_by_age()
        graphExamsByDate = exams_by_date()
        graphGender = patients_by_gender()
        graphInsurance = patients_by_insurance()
        return render(request, 'dashboard/statistics.html', {'graphAges': graphAges, 'graphGender': graphGender, 'graphInsurance': graphInsurance, 'graphToday': graphExamsByDate['graphToday'], 
        'graphLastSevenDays': graphExamsByDate['graphLastSevenDays'], 'graphLastMonth': graphExamsByDate['graphLastMonth'], 'graphThisYear': graphExamsByDate['graphThisYear'], 
        'graphAllYears': graphExamsByDate['graphAllYears']})
    except:
        return render(request, 'dashboard/statistics-error.html')
