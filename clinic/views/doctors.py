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
            return redirect("clinic:admin_panel")
        else:
            messages.error(request, 'Something went wrong. Please verify and try again.')
    else:
        form = AddOphthalmologistForm()
    return render(request, 'clinic/new_ophthalmologist.html', {'form': form})


@login_required
def edit_ophthalmologist(request, pk):
    doctor = get_object_or_404(Ophthalmologist, pk=pk)
    
    if request.method == 'POST':
        form = EditOphthalmologistForm(request.POST, instance=doctor)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ophthalmologist updated successfully!')
            return redirect('clinic:admin_panel')
        else:
            messages.error(request, 'Something went wrong. Please verify and try again.')
    else:
        form = EditOphthalmologistForm(instance=doctor)
    
    return render(request, 'clinic/edit_ophthalmologist.html', {'form': form})


@login_required
def delete_ophthalmologist(request, pk):
    if request.method == 'POST':
        doctor = Ophthalmologist.objects.filter(pk=pk).first()
        if doctor:
            doctor.delete()
            messages.success(request, f'Ophthalmologist with medical license {doctor.medical_license} deleted successfully!')
        else:
            messages.error(request, 'Ophthalmologist not found.')

    return redirect('clinic:admin_panel')
