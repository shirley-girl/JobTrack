from django import forms
from django.contrib.auth.models import User
from .models import UserProfile


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = UserProfile
        fields = ['phone_number', 'location']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user')
        super().__init__(*args, **kwargs)

        self.fields['email'].initial = self.user.email

        for field in self.fields.values():
            field.widget.attrs.update({
                'class': 'form-control'
            })

    def save(self, commit=True):
        profile = super().save(commit=False)

        self.user.email = self.cleaned_data['email']

        if commit:
            self.user.save()
            profile.save()

        return profile