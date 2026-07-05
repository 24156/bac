from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Session, Candidat


class SessionForm(forms.ModelForm):
    class Meta:
        model = Session
        fields = ['nom', 'annee', 'type_examen', 'date_publication', 'statut']
        widgets = {
            'date_publication': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'annee': forms.NumberInput(attrs={'class': 'form-control'}),
            'type_examen': forms.Select(attrs={'class': 'form-select'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
        }


class ImportExcelForm(forms.Form):
    session = forms.ModelChoiceField(
        queryset=Session.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Session cible"
    )
    fichier = forms.FileField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.xlsx,.xls'
        }),
        label="Fichier Excel"
    )

    def clean_fichier(self):
        fichier = self.cleaned_data['fichier']
        if not fichier.name.endswith(('.xlsx', '.xls')):
            raise forms.ValidationError(
                "Le fichier doit être au format Excel (.xlsx ou .xls)"
            )
        if fichier.size > 50 * 1024 * 1024:
            raise forms.ValidationError(
                "Le fichier ne doit pas dépasser 50 Mo"
            )
        return fichier


class AdminUserForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})


class RechercheForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Numéro, nom ou prénom...'
        })
    )
    session = forms.ModelChoiceField(
        queryset=Session.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    wilaya = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Wilaya'})
    )
    etablissement = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Établissement'})
    )
    serie = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Série'})
    )
    mention = forms.ChoiceField(
        choices=[('', 'Toutes')] + Candidat.MENTION_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    decision = forms.ChoiceField(
        choices=[('', 'Toutes')] + Candidat.DECISION_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    annee = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Année'})
    )
