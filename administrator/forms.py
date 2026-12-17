from django import forms
from .models import *
from .models import CustomUser
from ophthalmologist.models import Ophthalmologist, Patient

class CustomUserCreationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = CustomUser
        fields = ['email', 'first_name', 'last_name', 'password']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user

class AddOphthalmologistForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Password",
        help_text="Set a secure password for this ophthalmologist"
    )

    class Meta:
        model = Ophthalmologist
        fields = ['id', 'name', 'last_name', 'email', 'medical_license', 'specialty']

    def save(self, commit=True):
        # Build the Ophthalmologist object
        ophthalmologist = super().save(commit=False)
        
        if commit:
            ophthalmologist.save()  # Save the ophthalmologist to the database

            # Create the login account linked to this ophthalmologist
            user = CustomUser(
                email=ophthalmologist.email,
                first_name=ophthalmologist.name,
                last_name=ophthalmologist.last_name,
                ophthalmologist=ophthalmologist
            )
            
            # Use the password entered by the administrator
            raw_password = self.cleaned_data.get('password')
            
            # Store the password hashed, never in plain text
            user.set_password(raw_password)
            user.save()

        return ophthalmologist

class EditOphthalmologistForm(forms.ModelForm):
    class Meta:
        model = Ophthalmologist
        fields = ['name', 'last_name', 'email', 'medical_license', 'specialty']

class EditPatientForm(forms.ModelForm):
    gender = forms.ChoiceField(
        choices=[('Male', 'Male'), ('Female', 'Female')],
        widget=forms.Select(),
    )

    # 'doctor' is a dropdown of existing ophthalmologists
    doctor = forms.ModelChoiceField(
        queryset=Ophthalmologist.objects.all(),
        widget=forms.Select(),
        empty_label="Choose an ophthalmologist"
    )

    class Meta:
        model = Patient
        fields = ['identification', 'name', 'last_name', 'email', 'phone', 'date_of_birth', 'gender', 'address', 'health_insurance', 'doctor']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),  # Native date picker for date of birth
            'gender': forms.Select(),  # Gender is a ChoiceField, rendered as a dropdown
            'doctor': forms.Select(),  # Ophthalmologist dropdown
        }
