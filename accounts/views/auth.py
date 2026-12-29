"""Login, logout and self-registration."""



from django.contrib import messages
from django.contrib.auth import authenticate, logout
from django.contrib.auth import login as auth_login
from django.shortcuts import redirect, render

from accounts.forms import LoginForm, RegisterDoctorForm


# Create your views here.
def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:menu')

    if request.method == 'POST':
        form = RegisterDoctorForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Registration completed. You can now log in.')
            return redirect('accounts:login')
    else:
        form = RegisterDoctorForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    error_message = ""
    if request.method == 'POST':
        error_message = "Invalid e-mail or password. Please verify and try again."
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            # Authenticate the user
            user = authenticate(email=email, password=password)

            if user is not None:
                auth_login(request, user)

                return redirect('dashboard:menu')  # Go to the main menu
            else:
                return render(request, 'accounts/login.html', {'form': form, 'error_message': error_message})
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'error_message': error_message})


def logout_view(request):
    logout(request)
    return redirect('accounts:login')
