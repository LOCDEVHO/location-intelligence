from datetime import date
from django import forms
from .models import Branch, PersonnelAccount, PersonnelAssignment


class PersonnelCreateForm(forms.Form):
    ROLE_CHOICES = [
        ('HO', 'HO (Head Office - Nasional)'),
        ('SM', 'SM (Senior Manager)'),
        ('RLM', 'RLM (Regional Location Manager)'),
        ('LOCAM', 'LOCAM (Location Area Manager)'),
        ('LOCMAN', 'LOCMAN (Location Manager)'),
    ]

    personnel_id = forms.CharField(label="Personnel ID (Username Login)", max_length=30)
    name = forms.CharField(label="Nama Lengkap", max_length=150)
    role = forms.ChoiceField(choices=ROLE_CHOICES, label="Role")
    password = forms.CharField(
        label="Password Login Awal",
        widget=forms.PasswordInput(attrs={'placeholder': 'Minimal 6 karakter'}),
        min_length=6,
    )
    is_active = forms.BooleanField(label="Status Aktif", initial=True, required=False)

    assign_branch = forms.ModelChoiceField(
        queryset=Branch.objects.all().order_by('branch_id'),
        label="Penugasan Cabang Awal (Opsional)",
        required=False,
    )
    reports_to = forms.ModelChoiceField(
        queryset=PersonnelAssignment.objects.select_related('personnel', 'branch').filter(
            valid_to__isnull=True
        ).order_by('assignment_id'),
        label="Atasan Langsung / Reports To (Opsional)",
        required=False,
    )

    def clean_personnel_id(self):
        pid = self.cleaned_data['personnel_id'].strip().upper()
        if PersonnelAccount.objects.filter(personnel_id=pid).exists():
            raise forms.ValidationError(f"Personnel ID '{pid}' sudah digunakan.")
        return pid


class PersonnelUpdateForm(forms.ModelForm):
    ROLE_CHOICES = [
        ('HO', 'HO (Head Office - Nasional)'),
        ('SM', 'SM (Senior Manager)'),
        ('RLM', 'RLM (Regional Location Manager)'),
        ('LOCAM', 'LOCAM (Location Area Manager)'),
        ('LOCMAN', 'LOCMAN (Location Manager)'),
    ]

    role = forms.ChoiceField(choices=ROLE_CHOICES, label="Role")
    new_password = forms.CharField(
        label="Reset Password Baru (Kosongkan jika tidak diubah)",
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••'}),
        required=False,
        min_length=6,
    )

    class Meta:
        model = PersonnelAccount
        fields = ['name', 'role', 'is_active']


class AssignmentCreateForm(forms.Form):
    branch = forms.ModelChoiceField(
        queryset=Branch.objects.all().order_by('branch_id'),
        label="Cabang Cakupan",
        required=False,
    )
    reports_to_assignment = forms.ModelChoiceField(
        queryset=PersonnelAssignment.objects.select_related('personnel', 'branch').filter(
            valid_to__isnull=True
        ).order_by('assignment_id'),
        label="Reports To (Atasan)",
        required=False,
    )
    valid_from = forms.DateField(
        label="Berlaku Mulai",
        initial=date.today,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )