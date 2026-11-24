from datetime import date
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from accounts.models import Branch
from accounts.services import get_active_personnel, get_scoped_branch_ids, ho_required
from .models import (
    StoreLocation,
    StoreProfile,
    FactSpdMonthly,
    FactPnl,
)
from .forms import (
    StoreCreateForm,
    StoreUpdateForm,
)


# ==============================================================================
# DASHBOARD HOME VIEWS
# ==============================================================================

@login_required
def dashboard_overview(request):
    """
    Menampilkan performa toko (SPD, PERF%, CATEGORY, RANGE, dan PNL)
    sesuai role dan cakupan cabang user yang sedang login.
    """
    person = get_active_personnel(request)
    if not person:
        logout(request)
        messages.error(request, "Profil personel tidak ditemukan atau sudah dinonaktifkan.")
        return redirect('accounts:login')

    allowed_branch_ids = get_scoped_branch_ids(person)

    scoped_branches = Branch.objects.filter(
        branch_id__in=allowed_branch_ids
    ).order_by('branch_id')

    # Filter opsional dari UI
    selected_branch = request.GET.get('branch', '').strip()
    selected_format = request.GET.get('format', '').strip()
    selected_periode_str = request.GET.get('periode', '').strip()

    # Tentukan periode laporan (default: periode terbaru di fact_spd_monthly)
    available_periodes = list(
        FactSpdMonthly.objects.values_list('periode', flat=True)
        .distinct()
        .order_by('-periode')
    )

    selected_periode = None
    if selected_periode_str:
        try:
            selected_periode = date.fromisoformat(selected_periode_str)
        except ValueError:
            selected_periode = available_periodes[0] if available_periodes else None
    elif available_periodes:
        selected_periode = available_periodes[0]

    # Query profil toko aktif sesuai cakupan cabang
    stores_qs = StoreProfile.objects.select_related('loc__branch').filter(
        is_current=True,
        loc__branch_id__in=allowed_branch_ids,
    )

    if selected_branch and selected_branch in allowed_branch_ids:
        stores_qs = stores_qs.filter(loc__branch_id=selected_branch)

    if selected_format:
        stores_qs = stores_qs.filter(store_format__iexact=selected_format)

    stores_list = list(stores_qs.order_by('loc__branch_id', 'kdtk'))
    kdtk_list = [s.kdtk for s in stores_list]

    # Ambil data SPD dan PNL untuk periode terpilih dalam 2 query batch (anti N+1)
    spd_map = {}
    pnl_map = {}
    if selected_periode and kdtk_list:
        for spd_obj in FactSpdMonthly.objects.select_related('store').filter(
            periode=selected_periode,
            store_id__in=kdtk_list,
        ):
            spd_map[spd_obj.store_id] = spd_obj

        for pnl_obj in FactPnl.objects.filter(
            periode=selected_periode,
            store_id__in=kdtk_list,
        ):
            pnl_map[pnl_obj.store_id] = pnl_obj

    store_rows = []
    summary = {
        'total_stores': len(stores_list),
        'over_count': 0,
        'under_count': 0,
        'profit_count': 0,
        'loss_count': 0,
    }

    for store in stores_list:
        spd_rec = spd_map.get(store.kdtk)
        pnl_rec = pnl_map.get(store.kdtk)

        spd_cat = spd_rec.perf_category if spd_rec else None
        pnl_cat = pnl_rec.category if pnl_rec else None

        if spd_cat == 'OVER':
            summary['over_count'] += 1
        elif spd_cat == 'UNDER':
            summary['under_count'] += 1

        if pnl_cat == 'PROFIT':
            summary['profit_count'] += 1
        elif pnl_cat == 'LOSS':
            summary['loss_count'] += 1

        store_rows.append({
            'store': store,
            'spd': spd_rec,
            'pnl': pnl_rec,
        })

    context = {
        'person': person,
        'scoped_branches': scoped_branches,
        'available_periodes': available_periodes,
        'selected_periode': selected_periode,
        'selected_branch': selected_branch,
        'selected_format': selected_format,
        'summary': summary,
        'store_rows': store_rows,
    }
    return render(request, 'dashboard/dashboard.html', context)


# ==============================================================================
# MASTER TOKO VIEWS (KHUSUS ROLE HO)
# ==============================================================================

@login_required
@ho_required
def admin_store_list(request):
    """Daftar & pencarian Master Toko untuk pengelolaan oleh HO."""
    person = get_active_personnel(request)
    store_q = request.GET.get('sq', '').strip()

    stores_qs = StoreProfile.objects.select_related('loc__branch').order_by('-is_current', 'loc__branch_id', 'kdtk')
    if store_q:
        stores_qs = stores_qs.filter(
            Q(kdtk__icontains=store_q)
            | Q(store_name__icontains=store_q)
            | Q(loc__branch_id__icontains=store_q)
        )

    return render(request, 'admin_panel/store_list.html', {
        'person': person,
        'stores': stores_qs[:100],
        'total_stores_count': stores_qs.count(),
        'store_q': store_q,
    })


@login_required
@ho_required
@transaction.atomic
def admin_store_create(request):
    """Tambah toko baru sekaligus ke store_location dan store_profile."""
    person = get_active_personnel(request)

    if request.method == 'POST':
        form = StoreCreateForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            branch_obj = cd['branch']

            # 1. Insert ke store_location
            loc_obj = StoreLocation.objects.create(
                loc_id=cd['loc_id'],
                branch=branch_obj,
                province=cd['province'],
                regency=cd['regency'],
                district=cd['district'],
                village=cd['village'],
                status=cd['status'],
                created_at=timezone.now(),
            )

            # 2. Insert ke store_profile
            StoreProfile.objects.create(
                kdtk=cd['kdtk'],
                loc=loc_obj,
                branch_name=branch_obj.name if branch_obj else None,
                is_current=True,
                store_name=cd['store_name'],
                store_format=cd['store_format'],
                store_type=cd['store_type'],
                domain=cd['domain'],
                spdrab=cd['spdrab'],
                tglbuka=cd['tglbuka'],
            )

            messages.success(request, f"Toko {cd['kdtk']} - {cd['store_name']} berhasil ditambahkan.")
            return redirect('dashboard_master:store_list')
    else:
        form = StoreCreateForm()

    return render(request, 'admin_panel/store_form.html', {
        'person': person,
        'form': form,
        'mode': 'create',
    })


@login_required
@ho_required
@transaction.atomic
def admin_store_edit(request, kdtk):
    """Update field profil toko (store_profile) dan lokasi (store_location)."""
    person = get_active_personnel(request)
    store = get_object_or_404(StoreProfile.objects.select_related('loc__branch'), kdtk=kdtk)

    if request.method == 'POST':
        form = StoreUpdateForm(request.POST, instance=store)
        if form.is_valid():
            updated_store = form.save(commit=False)
            branch_obj = form.cleaned_data.get('branch')

            if branch_obj:
                updated_store.branch_name = branch_obj.name

            updated_store.save()

            # Update tabel induk store_location jika terhubung
            if updated_store.loc:
                loc = updated_store.loc
                loc.branch = branch_obj
                loc.status = form.cleaned_data.get('location_status') or loc.status
                loc.province = form.cleaned_data.get('province')
                loc.regency = form.cleaned_data.get('regency')
                loc.save()

            messages.success(request, f"Data toko {store.kdtk} berhasil diperbarui.")
            return redirect('dashboard_master:store_list')
    else:
        form = StoreUpdateForm(instance=store)

    return render(request, 'admin_panel/store_form.html', {
        'person': person,
        'form': form,
        'store': store,
        'mode': 'edit',
    })