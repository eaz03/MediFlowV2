"""Doctor creation, editing and deletion."""



from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from clinic.forms import AddOphthalmologistForm, EditOphthalmologistForm
from clinic.models import Ophthalmologist


@login_required
def new_ophthalmologist(request):
    if request.method == 'POST':
        form = AddOphthalmologistForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ophthalmologist created successfully!')
            return redirect("administrator")
        else:
            messages.error(request, 'Something went wrong. Please verify and try again.')
    else:
        form = AddOphthalmologistForm()
    return render(request, 'clinic/new_ophthalmologist.html', {'form': form})


@login_required
def edit_ophthalmologist(request, medical_license):
    doctor = get_object_or_404(Ophthalmologist, medical_license=medical_license)
    
    if request.method == 'POST':
        form = EditOphthalmologistForm(request.POST, instance=doctor)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ophthalmologist updated successfully!')
            return redirect('administrator')
        else:
            messages.error(request, 'Something went wrong. Please verify and try again.')
    else:
        form = EditOphthalmologistForm(instance=doctor)
    
    return render(request, 'clinic/edit_ophthalmologist.html', {'form': form})


@login_required
def delete_ophthalmologist(request, medical_license):
    if request.method == 'POST':
        ophthalmologist = Ophthalmologist.objects.get(medical_license=medical_license)
        if ophthalmologist:
            ophthalmologist.delete()
            messages.success(request, f'Ophthalmologist with medical license {medical_license} deleted successfully!')
        else:
            messages.error(request, f'Ophthalmologist with medical license {medical_license} not found.')
        return redirect('administrator')

    return redirect('administrator')
