"""Creates a doctor record and its login account (see open question Q1 in CLAUDE.md)."""


from django import forms

from accounts.models import CustomUser
from clinic.models import Ophthalmologist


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
