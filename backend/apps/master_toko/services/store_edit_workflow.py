from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from django.db import IntegrityError, connections, transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.master_toko.models import StoreEditRequest
from apps.master_toko.services.analytics import resolve_hierarchy_rows
from apps.master_toko.services.store_admin import get_admin_store_detail, update_admin_store


class WorkflowPermissionError(Exception):
    """User tidak memiliki hak akses terhadap tiket ini."""


class WorkflowStateError(Exception):
    """Transisi status tidak valid untuk state tiket saat ini."""


class WorkflowConflictError(Exception):
    """Sudah terdapat request aktif untuk KDTK yang sama."""


class WorkflowNotFoundError(Exception):
    """Tiket atau toko tidak ditemukan."""


def _normalize_value(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, str):
        s = val.strip()
        return s if s != "" else None
    return val


def _get_allowed_branch_codes_for_locam(user: User) -> set[str]:
    scoped_rows, _ = resolve_hierarchy_rows(user)
    return {
        (row.get("CABANG") or "").strip().upper()
        for row in scoped_rows
        if (row.get("CABANG") or "").strip()
    }


def _compute_delta(before_snapshot: dict, draft_payload: dict) -> tuple[dict, list[dict]]:
    """
    Hitung hanya field yang berubah antara before_snapshot dan draft_payload.
    Mengembalikan (delta_payload, changed_fields_list).
    """
    delta_payload: dict[str, dict] = {}
    changed_fields: list[dict] = []

    for section in ("location", "profile"):
        before_sec = (before_snapshot or {}).get(section) or {}
        draft_sec = (draft_payload or {}).get(section) or {}
        if not isinstance(draft_sec, dict):
            continue

        sec_delta: dict[str, Any] = {}
        for field, new_raw in draft_sec.items():
            old_val = _normalize_value(before_sec.get(field))
            new_val = _normalize_value(new_raw)
            if old_val != new_val:
                sec_delta[field] = new_val
                changed_fields.append(
                    {
                        "section": section,
                        "field": field,
                        "before": old_val,
                        "after": new_val,
                    }
                )
        if sec_delta:
            delta_payload[section] = sec_delta

    return delta_payload, changed_fields


def serialize_request(req: StoreEditRequest, include_payloads: bool = False) -> dict:
    data = {
        "id": req.id,
        "kdtk": req.kdtk,
        "loc_id": req.loc_id,
        "store_name": req.store_name,
        "branch_id": req.branch_id,
        "requester_role": req.requester_role,
        "requested_by_nik": req.requested_by_nik,
        "requested_by_name": req.requested_by_name,
        "requested_at": _normalize_value(req.requested_at),
        "status": req.status,
        "changed_fields_count": len(req.changed_fields or []),
        "reviewed_by_nik": req.reviewed_by_nik,
        "reviewed_by_name": req.reviewed_by_name,
        "reviewed_at": _normalize_value(req.reviewed_at),
        "submitted_at": _normalize_value(req.submitted_at),
        "published_by_nik": req.published_by_nik,
        "published_by_name": req.published_by_name,
        "published_at": _normalize_value(req.published_at),
        "rejection_reason": req.rejection_reason,
        "updated_at": _normalize_value(req.updated_at),
    }
    if include_payloads:
        data["before_snapshot"] = req.before_snapshot
        data["draft_payload"] = req.draft_payload
        data["changed_fields"] = req.changed_fields or []
    return data


def _assert_can_review(user: User, req: StoreEditRequest) -> None:
    if user.is_superadmin:
        return
    if user.role == User.RoleChoices.LOCAM:
        if req.requester_role != User.RoleChoices.CABANG:
            raise WorkflowPermissionError("LOCAM hanya dapat memproses request dari role CABANG.")
        allowed_branches = _get_allowed_branch_codes_for_locam(user)
        if req.branch_id.strip().upper() not in allowed_branches:
            raise WorkflowPermissionError("Toko ini berada di luar cakupan cabang LOCAM Anda.")
        return
    raise WorkflowPermissionError("Anda tidak memiliki izin untuk memproses request approval.")


def _assert_can_view(user: User, req: StoreEditRequest) -> None:
    if user.is_superadmin:
        return
    if user.role == User.RoleChoices.LOCAM:
        if req.status not in StoreEditRequest.ACTIVE_STATUSES:
            raise WorkflowPermissionError("LOCAM hanya dapat melihat tiket berstatus aktif.")
        _assert_can_review(user, req)
        return
    if user.role == User.RoleChoices.CABANG:
        user_branch = (user.kode_cabang or user.username or "").strip().upper()
        if req.branch_id.strip().upper() != user_branch:
            raise WorkflowPermissionError("Anda hanya dapat melihat request milik cabang Anda sendiri.")
        return
    if user.is_admin:
        if req.requested_by_nik != user.nik:
            raise WorkflowPermissionError("Admin hanya dapat melihat request yang diajukan sendiri.")
        return
    raise WorkflowPermissionError("Anda tidak memiliki izin untuk melihat request ini.")


def create_store_edit_request(user: User, kdtk: str) -> StoreEditRequest:
    """Mengajukan tiket edit baru (status = REQUESTED) dengan snapshot awal toko."""
    if not (user.role == User.RoleChoices.CABANG or user.is_admin or user.is_superadmin):
        raise WorkflowPermissionError("Role Anda tidak diizinkan mengajukan request edit toko.")

    detail = get_admin_store_detail(kdtk)
    if not detail:
        raise WorkflowNotFoundError(f"Toko dengan KDTK '{kdtk.upper()}' tidak ditemukan.")

    ctx = detail["context"]
    branch_id = (ctx.get("branch_id") or "").strip().upper()

    if user.role == User.RoleChoices.CABANG:
        user_branch = (user.kode_cabang or user.username or "").strip().upper()
        if branch_id != user_branch:
            raise WorkflowPermissionError("Anda hanya dapat mengajukan edit untuk toko di cabang Anda sendiri.")

    now_ts = timezone.now()
    snapshot = {
        "location": detail["location"],
        "profile": detail["profile"],
    }

    try:
        with transaction.atomic(using="master_toko_db"):
            req = StoreEditRequest.objects.using("master_toko_db").create(
                kdtk=ctx["kdtk"],
                loc_id=ctx.get("loc_id"),
                store_name=detail["profile"].get("store_name"),
                branch_id=branch_id,
                requester_role=user.role,
                requested_by_nik=user.nik,
                requested_by_name=user.full_name or user.username,
                requested_at=now_ts,
                status=StoreEditRequest.StatusChoices.REQUESTED,
                before_snapshot=snapshot,
                updated_at=now_ts,
            )
    except IntegrityError as exc:
        raise WorkflowConflictError(
            f"Toko {ctx['kdtk']} sudah memiliki request edit aktif yang sedang berjalan."
        ) from exc

    return req


def list_store_edit_requests(
    user: User,
    status_filter: str = "",
    branch_id: str = "",
    kdtk: str = "",
    limit: int = 100,
) -> list[StoreEditRequest]:
    qs = StoreEditRequest.objects.using("master_toko_db").all()

    if user.is_superadmin:
        pass
    elif user.role == User.RoleChoices.LOCAM:
        allowed_branches = _get_allowed_branch_codes_for_locam(user)
        if not allowed_branches:
            return []
        qs = qs.filter(
            status__in=StoreEditRequest.ACTIVE_STATUSES,
            requester_role=User.RoleChoices.CABANG,
            branch_id__in=allowed_branches,
        )
    elif user.role == User.RoleChoices.CABANG:
        user_branch = (user.kode_cabang or user.username or "").strip().upper()
        qs = qs.filter(branch_id=user_branch)
    elif user.is_admin:
        qs = qs.filter(requested_by_nik=user.nik)
    else:
        return []

    if status_filter:
        qs = qs.filter(status=status_filter.strip().upper())
    if branch_id:
        qs = qs.filter(branch_id=branch_id.strip().upper())
    if kdtk:
        qs = qs.filter(kdtk__iexact=kdtk.strip().upper())

    return list(qs.order_by("-requested_at", "-id")[: min(max(int(limit), 1), 500)])


def get_store_edit_request_detail(user: User, request_id: int) -> StoreEditRequest:
    req = StoreEditRequest.objects.using("master_toko_db").filter(id=request_id).first()
    if not req:
        raise WorkflowNotFoundError(f"Request #{request_id} tidak ditemukan.")
    _assert_can_view(user, req)
    return req


def approve_store_edit_request(user: User, request_id: int) -> StoreEditRequest:
    """Tahap 1 Approve: REQUESTED -> ALLOWED."""
    now_ts = timezone.now()
    with transaction.atomic(using="master_toko_db"):
        req = (
            StoreEditRequest.objects.using("master_toko_db")
            .select_for_update()
            .filter(id=request_id)
            .first()
        )
        if not req:
            raise WorkflowNotFoundError(f"Request #{request_id} tidak ditemukan.")
        _assert_can_review(user, req)
        if req.status != StoreEditRequest.StatusChoices.REQUESTED:
            raise WorkflowStateError(f"Hanya tiket berstatus REQUESTED yang dapat di-approve (saat ini: {req.status}).")

        req.status = StoreEditRequest.StatusChoices.ALLOWED
        req.reviewed_by_nik = user.nik
        req.reviewed_by_name = user.full_name or user.username
        req.reviewed_at = now_ts
        req.updated_at = now_ts
        req.save(
            using="master_toko_db",
            update_fields=[
                "status",
                "reviewed_by_nik",
                "reviewed_by_name",
                "reviewed_at",
                "updated_at",
            ],
        )
    return req


def reject_store_edit_request(user: User, request_id: int, reason: str = "") -> StoreEditRequest:
    """Early Reject: REQUESTED -> REJECTED."""
    now_ts = timezone.now()
    with transaction.atomic(using="master_toko_db"):
        req = (
            StoreEditRequest.objects.using("master_toko_db")
            .select_for_update()
            .filter(id=request_id)
            .first()
        )
        if not req:
            raise WorkflowNotFoundError(f"Request #{request_id} tidak ditemukan.")
        _assert_can_review(user, req)
        if req.status != StoreEditRequest.StatusChoices.REQUESTED:
            raise WorkflowStateError(f"Hanya tiket berstatus REQUESTED yang dapat di-reject (saat ini: {req.status}).")

        req.status = StoreEditRequest.StatusChoices.REJECTED
        req.rejection_reason = (reason or "").strip() or None
        req.reviewed_by_nik = user.nik
        req.reviewed_by_name = user.full_name or user.username
        req.reviewed_at = now_ts
        req.updated_at = now_ts
        req.save(
            using="master_toko_db",
            update_fields=[
                "status",
                "rejection_reason",
                "reviewed_by_nik",
                "reviewed_by_name",
                "reviewed_at",
                "updated_at",
            ],
        )
    return req


def submit_store_edit_draft(user: User, request_id: int, draft_payload: dict) -> StoreEditRequest:
    """Pengajuan Draft (tombol Send): ALLOWED -> EDITED."""
    now_ts = timezone.now()
    with transaction.atomic(using="master_toko_db"):
        req = (
            StoreEditRequest.objects.using("master_toko_db")
            .select_for_update()
            .filter(id=request_id)
            .first()
        )
        if not req:
            raise WorkflowNotFoundError(f"Request #{request_id} tidak ditemukan.")

        if user.role == User.RoleChoices.CABANG:
            user_branch = (user.kode_cabang or user.username or "").strip().upper()
            if req.branch_id.strip().upper() != user_branch:
                raise WorkflowPermissionError("Anda hanya dapat mengirim draft untuk toko di cabang Anda sendiri.")
        elif user.is_admin:
            if req.requested_by_nik != user.nik:
                raise WorkflowPermissionError("Admin hanya dapat mengirim draft untuk request miliknya sendiri.")
        elif not user.is_superadmin:
            raise WorkflowPermissionError("Role Anda tidak diizinkan mengirim draft edit toko.")

        if req.status != StoreEditRequest.StatusChoices.ALLOWED:
            raise WorkflowStateError(f"Draft hanya dapat dikirim saat status ALLOWED (saat ini: {req.status}).")

        delta_payload, changed_fields = _compute_delta(req.before_snapshot or {}, draft_payload or {})
        if not changed_fields:
            raise WorkflowStateError("Tidak ada perubahan field yang terdeteksi dari data awal.")

        req.status = StoreEditRequest.StatusChoices.EDITED
        req.draft_payload = delta_payload
        req.changed_fields = changed_fields
        req.submitted_at = now_ts
        req.updated_at = now_ts
        req.save(
            using="master_toko_db",
            update_fields=["status", "draft_payload", "changed_fields", "submitted_at", "updated_at"],
        )
    return req


def publish_store_edit_request(user: User, request_id: int) -> StoreEditRequest:
    """Tahap 2 Publish: EDITED -> PUBLISHED dengan Atomic Delta-Only Upsert."""
    now_ts = timezone.now()
    with transaction.atomic(using="master_toko_db"):
        req = (
            StoreEditRequest.objects.using("master_toko_db")
            .select_for_update()
            .filter(id=request_id)
            .first()
        )
        if not req:
            raise WorkflowNotFoundError(f"Request #{request_id} tidak ditemukan.")
        _assert_can_review(user, req)
        if req.status != StoreEditRequest.StatusChoices.EDITED:
            raise WorkflowStateError(f"Hanya tiket berstatus EDITED yang dapat di-publish (saat ini: {req.status}).")

        draft = req.draft_payload or {}
        location_delta = draft.get("location") or {}
        profile_delta = draft.get("profile") or {}

        updated_store = update_admin_store(
            kdtk=req.kdtk,
            location_data=location_delta,
            profile_data=profile_delta,
            updated_by_nik=user.nik,
        )
        if not updated_store:
            raise WorkflowNotFoundError(f"Toko {req.kdtk} tidak ditemukan saat proses publish.")

        req.status = StoreEditRequest.StatusChoices.PUBLISHED
        req.store_name = updated_store["profile"].get("store_name") or req.store_name
        req.published_by_nik = user.nik
        req.published_by_name = user.full_name or user.username
        req.published_at = now_ts
        req.updated_at = now_ts
        req.save(
            using="master_toko_db",
            update_fields=[
                "status",
                "store_name",
                "published_by_nik",
                "published_by_name",
                "published_at",
                "updated_at",
            ],
        )
    return req


def revert_store_edit_request(user: User, request_id: int, reason: str = "") -> StoreEditRequest:
    """Revert Draft: EDITED -> REVERTED."""
    now_ts = timezone.now()
    with transaction.atomic(using="master_toko_db"):
        req = (
            StoreEditRequest.objects.using("master_toko_db")
            .select_for_update()
            .filter(id=request_id)
            .first()
        )
        if not req:
            raise WorkflowNotFoundError(f"Request #{request_id} tidak ditemukan.")
        _assert_can_review(user, req)
        if req.status != StoreEditRequest.StatusChoices.EDITED:
            raise WorkflowStateError(f"Hanya tiket berstatus EDITED yang dapat di-revert (saat ini: {req.status}).")

        req.status = StoreEditRequest.StatusChoices.REVERTED
        req.rejection_reason = (reason or "").strip() or None
        req.reviewed_by_nik = user.nik
        req.reviewed_by_name = user.full_name or user.username
        req.reviewed_at = now_ts
        req.updated_at = now_ts
        req.save(
            using="master_toko_db",
            update_fields=[
                "status",
                "rejection_reason",
                "reviewed_by_nik",
                "reviewed_by_name",
                "reviewed_at",
                "updated_at",
            ],
        )
    return req
