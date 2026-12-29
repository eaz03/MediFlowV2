"""Account creation by a logged-in user."""



from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.forms import CustomUserCreationForm


@login_required
def create_user(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('dashboard:menu')  
    else:
        form = CustomUserCreationForm()

    return render(request, 'accounts/user_create.html', {'form': form})
