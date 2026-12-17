from django import forms

from clinic.models import Ophthalmologist, Patient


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
