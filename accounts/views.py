import uuid
from datetime import date
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.utils import timezone
from .models import PersonnelAccount, PersonnelAssignment
from .forms import PersonnelCreateForm, PersonnelUpdateForm, AssignmentCreateForm
from .services import get_active_personnel, ho_required


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_master:overview')

    if request.method == 'POST':
        pid = request.POST.get('personnel_id', '').strip().upper()
        password = request.POST.get('password', '')

        person = PersonnelAccount.objects.filter(personnel_id=pid).first()
        if not person:
            messages.error(request, f"Personnel ID '{pid}' tidak terdaftar.")
            return render(request, 'accounts/login.html')

        if not person.is_active:
            messages.error(request, "Akun Anda berstatus NONAKTIF. Hubungi Head Office.")
            return render(request, 'accounts/login.html')

        user = authenticate(request, username=pid, password=password)
        if user is not None and user.is_active:
            login(request, user)
            return redirect('dashboard_master:overview')
        else:
            messages.error(request, "Password salah atau kredensial login belum diaktifkan.")

    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    return redirect('accounts:login')


@login_required
@ho_required
def account_list(request):
    person = get_active_personnel(request)
    acc_q = request.GET.get('aq', '').strip()

    accounts_qs = PersonnelAccount.objects.prefetch_related('assignments__branch').order_by(
        '-is_active', 'role', 'personnel_id'
    )
    if acc_q:
        accounts_qs = accounts_qs.filter(
            Q(personnel_id__icontains=acc_q)
            | Q(name__icontains=acc_q)
            | Q(role__icontains=acc_q)
        )

    return render(request, 'accounts/account_list.html', {
        'person': person,
        'accounts': accounts_qs,
        'acc_q': acc_q,
    })


@login_required
@ho_required
@transaction.atomic
def account_create(request):
    person = get_active_personnel(request)

    if request.method == 'POST':
        form = PersonnelCreateForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            pid = cd['personnel_id']

            new_acc = PersonnelAccount.objects.create(
                personnel_id=pid,
                name=cd['name'],
                role=cd['role'],
                account_id=uuid.uuid4(),
                is_active=cd['is_active'],
                created_at=timezone.now(),
            )

            django_user, _ = User.objects.get_or_create(username=pid)
            django_user.first_name = cd['name'][:150]
            django_user.is_active = bool(cd['is_active'])
            django_user.set_password(cd['password'])
            django_user.save()

            if cd['assign_branch'] or cd['reports_to']:
                branch_code = cd['assign_branch'].branch_id if cd['assign_branch'] else 'NASIONAL'
                assign_id = f"ASG-{pid}-{branch_code}-{uuid.uuid4().hex[:4].upper()}"
                PersonnelAssignment.objects.create(
                    assignment_id=assign_id,
                    personnel=new_acc,
                    branch=cd['assign_branch'],
                    reports_to_assignment=cd['reports_to'],
                    valid_from=date.today(),
                )

            messages.success(request, f"Akun {pid} ({new_acc.name}) berhasil dibuat.")
            return redirect('accounts:account_list')
    else:
        form = PersonnelCreateForm()

    return render(request, 'accounts/account_form.html', {
        'person': person,
        'form': form,
        'mode': 'create',
    })


@login_required
@ho_required
@transaction.atomic
def account_edit(request, personnel_id):
    person = get_active_personnel(request)
    account = get_object_or_404(PersonnelAccount, personnel_id=personnel_id)
    assignments = PersonnelAssignment.objects.select_related(
        'branch', 'reports_to_assignment__personnel'
    ).filter(personnel=account).order_by('-valid_from')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            form = PersonnelUpdateForm(request.POST, instance=account)
            assign_form = AssignmentCreateForm()
            if form.is_valid():
                updated_acc = form.save()
                django_user, _ = User.objects.get_or_create(username=updated_acc.personnel_id)
                django_user.is_active = bool(updated_acc.is_active)
                new_pwd = form.cleaned_data.get('new_password')
                if new_pwd:
                    django_user.set_password(new_pwd)
                django_user.save()

                messages.success(request, f"Profil & kredensial akun {account.personnel_id} berhasil diperbarui.")
                return redirect('accounts:account_edit', personnel_id=account.personnel_id)

        elif action == 'add_assignment':
            form = PersonnelUpdateForm(instance=account)
            assign_form = AssignmentCreateForm(request.POST)
            if assign_form.is_valid():
                cd = assign_form.cleaned_data
                branch_code = cd['branch'].branch_id if cd['branch'] else 'MULTI'
                assign_id = f"ASG-{account.personnel_id}-{branch_code}-{uuid.uuid4().hex[:4].upper()}"
                PersonnelAssignment.objects.create(
                    assignment_id=assign_id,
                    personnel=account,
                    branch=cd['branch'],
                    reports_to_assignment=cd['reports_to_assignment'],
                    valid_from=cd['valid_from'],
                )
                messages.success(request, f"Penugasan baru ({assign_id}) ditambahkan.")
                return redirect('accounts:account_edit', personnel_id=account.personnel_id)

        elif action == 'end_assignment':
            assign_id = request.POST.get('assignment_id')
            asg = get_object_or_404(PersonnelAssignment, assignment_id=assign_id, personnel=account)
            asg.valid_to = date.today()
            asg.save()
            messages.warning(request, f"Penugasan {assign_id} dinonaktifkan per hari ini.")
            return redirect('accounts:account_edit', personnel_id=account.personnel_id)
    else:
        form = PersonnelUpdateForm(instance=account)
        assign_form = AssignmentCreateForm()

    return render(request, 'accounts/account_form.html', {
        'person': person,
        'form': form,
        'assign_form': assign_form,
        'account': account,
        'assignments': assignments,
        'mode': 'edit',
    })


@login_required
@ho_required
@transaction.atomic
def account_toggle_status(request, personnel_id):
    if request.method == 'POST':
        account = get_object_or_404(PersonnelAccount, personnel_id=personnel_id)
        account.is_active = not bool(account.is_active)
        account.save()

        User.objects.filter(username=account.personnel_id).update(is_active=bool(account.is_active))
        status_label = "diaktifkan" if account.is_active else "dinonaktifkan"
        messages.success(request, f"Akun {account.personnel_id} ({account.name}) berhasil {status_label}.")
    return redirect('accounts:account_list')