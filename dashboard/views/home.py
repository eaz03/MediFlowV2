"""Main menu and information pages."""



from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def menu(request):
    return render(request, 'dashboard/menu.html')


def about(request):
    return render(request, 'dashboard/about.html')


def tutorial(request):
    return render(request, 'dashboard/tutorial.html')
