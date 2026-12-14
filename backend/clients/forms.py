from django import forms
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from .models import Client

PHONE = forms.RegexField(
    regex=r"^\+?[0-9 (][0-9 ()-]{7,19}$",
    max_length=20,
    label="Telefone",
)


class RegistrationForm(forms.Form):
    first_name = forms.CharField(max_length=150, label="Nome")
    last_name = forms.CharField(max_length=150, label="Sobrenome")
    email = forms.EmailField(max_length=150)
    phone = PHONE
    password = forms.CharField(
        strip=False,
        max_length=4096,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    confirm_password = forms.CharField(
        strip=False,
        max_length=4096,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Este email já está cadastrado.")
        return email

    def clean(self):
        data = super().clean()
        password = data.get("password")
        if password is not None:
            if data.get("confirm_password") != password:
                self.add_error("confirm_password", "As senhas não coincidem.")
            user = User(
                username=data.get("email", ""),
                email=data.get("email", ""),
                first_name=data.get("first_name", ""),
                last_name=data.get("last_name", ""),
            )
            try:
                validate_password(password, user)
            except forms.ValidationError as error:
                self.add_error("password", error)
        return data


class ClientForm(forms.ModelForm):
    phone = PHONE
    monthly_fee = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=0,
        required=False,
        label="Mensalidade",
    )

    class Meta:
        model = Client
        fields = ("first_name", "last_name", "phone", "gender", "due_date", "monthly_fee")
        widgets = {"due_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}
        labels = {
            "first_name": "Nome",
            "last_name": "Sobrenome",
            "gender": "Gênero",
            "due_date": "Vencimento",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if settings.DEMO_MODE:
            self.fields["phone"].disabled = True
            self.fields["phone"].label = "Telefone fictício"
            self.initial["phone"] = self.instance.phone or "00000000000"

    def clean_monthly_fee(self):
        return self.cleaned_data["monthly_fee"] or 0
