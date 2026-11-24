from datetime import date
from functools import wraps
from django.db.models import Q
from django.shortcuts import redirect
from django.contrib import messages
from .models import Branch, PersonnelAccount, PersonnelAssignment


def get_active_personnel(request):
    """Ambil profil PersonnelAccount yang terhubung dengan session user login."""
    if not request.user.is_authenticated:
        return None
    return PersonnelAccount.objects.filter(
        personnel_id__iexact=request.user.username,
        is_active=True,
    ).first()


def ho_required(view_func):
    """Decorator pembatas akses khusus role Head Office (HO)."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        person = get_active_personnel(request)
        if not person or (person.role or '').upper().strip() != 'HO':
            messages.error(request, "Akses ditolak. Fitur ini hanya untuk Head Office (HO).")
            return redirect('dashboard_master:overview')
        return view_func(request, *args, **kwargs)
    return _wrapped


def get_scoped_branch_ids(person):
    """Telusuri hierarki personnel_assignment (termasuk reports_to_assignment) untuk cakupan cabang."""
    if not person or not person.is_active:
        return []

    role = (person.role or '').upper().strip()
    if role == 'HO':
        return list(Branch.objects.values_list('branch_id', flat=True))

    today = date.today()
    active_filter = Q(valid_to__isnull=True) | Q(valid_to__gte=today)

    root_assignments = list(
        PersonnelAssignment.objects.filter(active_filter, personnel=person)
        .values('assignment_id', 'branch_id')
    )
    if not root_assignments:
        return []

    branch_ids = {row['branch_id'] for row in root_assignments if row['branch_id']}
    frontier_ids = [row['assignment_id'] for row in root_assignments]
    visited_ids = set(frontier_ids)

    while frontier_ids:
        subordinates = list(
            PersonnelAssignment.objects.filter(
                active_filter,
                reports_to_assignment_id__in=frontier_ids
            ).values('assignment_id', 'branch_id')
        )
        next_frontier = []
        for sub in subordinates:
            aid = sub['assignment_id']
            if aid not in visited_ids:
                visited_ids.add(aid)
                next_frontier.append(aid)
                if sub['branch_id']:
                    branch_ids.add(sub['branch_id'])
        frontier_ids = next_frontier

    return sorted(branch_ids)