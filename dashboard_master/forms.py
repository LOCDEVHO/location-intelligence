from django import forms
from accounts.models import Branch
from .models import StoreLocation, StoreProfile


class StoreCreateForm(forms.Form):
    # Data StoreLocation
    loc_id = forms.CharField(label="Location ID (loc_id)", max_length=50)
    branch = forms.ModelChoiceField(
        queryset=Branch.objects.all().order_by('branch_id'),
        label="Cabang",
    )
    province = forms.CharField(label="Provinsi", required=False)
    regency = forms.CharField(label="Kabupaten/Kota", required=False)
    district = forms.CharField(label="Kecamatan", required=False)
    village = forms.CharField(label="Kelurahan/Desa", required=False)
    status = forms.ChoiceField(
        choices=[('ACTIVE', 'ACTIVE'), ('INACTIVE', 'INACTIVE'), ('PIPELINE', 'PIPELINE')],
        initial='ACTIVE',
        label="Status Lokasi",
    )

    # Data StoreProfile
    kdtk = forms.CharField(label="Kode Toko (KDTK)", max_length=20)
    store_name = forms.CharField(label="Nama Toko", max_length=150)
    store_format = forms.ChoiceField(
        choices=[
            ('REG', 'REG (Regular)'),
            ('FRC', 'FRC (Franchise)'),
            ('FRESH', 'FRESH'),
            ('POINT', 'POINT / Point Coffee'),
        ],
        initial='REG',
        label="Format Toko",
    )
    store_type = forms.CharField(label="Store Type", required=False)
    domain = forms.CharField(label="Domain (Residential/Traffic)", required=False)
    spdrab = forms.FloatField(label="SPD RAB (Target)", required=False)
    tglbuka = forms.DateField(
        label="Tanggal Buka",
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    def clean_kdtk(self):
        kdtk = self.cleaned_data['kdtk'].strip().upper()
        if StoreProfile.objects.filter(kdtk=kdtk).exists():
            raise forms.ValidationError(f"KDTK '{kdtk}' sudah terdaftar di database.")
        return kdtk

    def clean_loc_id(self):
        loc_id = self.cleaned_data['loc_id'].strip().upper()
        if StoreLocation.objects.filter(loc_id=loc_id).exists():
            raise forms.ValidationError(f"Location ID '{loc_id}' sudah terdaftar.")
        return loc_id


class StoreUpdateForm(forms.ModelForm):
    branch = forms.ModelChoiceField(
        queryset=Branch.objects.all().order_by('branch_id'),
        label="Cabang",
        required=False,
    )
    location_status = forms.ChoiceField(
        choices=[('ACTIVE', 'ACTIVE'), ('INACTIVE', 'INACTIVE'), ('CLOSED', 'CLOSED')],
        label="Status Lokasi",
        required=False,
    )
    province = forms.CharField(label="Provinsi", required=False)
    regency = forms.CharField(label="Kabupaten/Kota", required=False)

    class Meta:
        model = StoreProfile
        fields = [
            'store_name',
            'store_format',
            'store_type',
            'domain',
            'subdomain',
            'socioclass',
            'spdrab',
            'spdrab_dry',
            'spdrab_coffee',
            'spdrab_noncoffee',
            'tglbuka',
            'tgltutup',
            'is_current',
            'luas_tanah_m2',
            'luas_bangunan_m2',
            'luas_sales_area_m2',
            'luas_parkir_m2',
        ]
        widgets = {
            'tglbuka': forms.DateInput(attrs={'type': 'date'}),
            'tgltutup': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.loc:
            self.fields['branch'].initial = self.instance.loc.branch
            self.fields['location_status'].initial = self.instance.loc.status
            self.fields['province'].initial = self.instance.loc.province
            self.fields['regency'].initial = self.instance.loc.regency