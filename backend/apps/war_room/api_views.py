from rest_framework.permissions import IsAuthenticated
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrSuperadmin
from apps.war_room.models import (
    WarRoomBranchSession,
    WarRoomPublishSession,
    WarRoomStore,
)
from apps.war_room.serializers import (
    WarRoomPublishRequestSerializer,
    WarRoomStoreSubmitSerializer,
)
from apps.war_room.services.war_room_exports import (
    export_war_room_branch_pdf,
    export_war_room_branch_xlsx,
)
from apps.war_room.services.war_room_storage import create_signed_photo_url
from apps.war_room.services.war_room_service import (
    get_active_stores_for_user,
    get_candidate_stores,
    get_war_room_setup_options,
    publish_war_room_session,
    submit_war_room_store,
)


class WarRoomSetupOptionsAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get(self, request):
        return Response(get_war_room_setup_options())


class WarRoomCandidateStoresAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def get(self, request):
        region = request.query_params.get("region", "")
        periode_spd = request.query_params.get("periode_spd_monthly", "")
        periode_pnl = request.query_params.get("periode_pnl", "")
        exclude_raw = request.query_params.get("exclude_go_months", "")
        exclude_list = [x.strip() for x in exclude_raw.split(",") if x.strip()]
        if not (region and periode_spd and periode_pnl):
            return Response(
                {"detail": "region, periode_spd_monthly, dan periode_pnl wajib diisi."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        rows = get_candidate_stores(
            region=region,
            periode_spd_monthly=periode_spd,
            periode_pnl=periode_pnl,
            exclude_go_months=exclude_list,
        )
        return Response({"count": len(rows), "results": rows})


class WarRoomSessionListPublishAPIView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.IsAuthenticated()]
        return [IsAdminOrSuperadmin()]

    def get(self, request):
        sessions = (
            WarRoomPublishSession.objects.using("master_toko_db")
            .prefetch_related("branch_sessions")
            .order_by("-publish_date", "-id")[:50]
        )
        results = []
        for s in sessions:
            branches = [
                {
                    "id": b.id,
                    "cabang": b.cabang,
                    "status": b.status,
                    "released_at": b.released_at,
                }
                for b in s.branch_sessions.all()
            ]
            results.append(
                {
                    "id": s.id,
                    "publish_date": s.publish_date.strftime("%Y-%m-%d"),
                    "region": s.region,
                    "periode_spd_monthly": s.periode_spd_monthly.strftime("%Y-%m-%d"),
                    "periode_pnl": s.periode_pnl.strftime("%Y-%m-%d"),
                    "published_by_nik": s.published_by_nik,
                    "is_active": s.is_active,
                    "branches": branches,
                }
            )
        return Response({"count": len(results), "results": results})

    def post(self, request):
        ser = WarRoomPublishRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        cd = ser.validated_data
        session = publish_war_room_session(
            published_by_nik=request.user.nik,
            publish_date=cd["publish_date"],
            region=cd["region"],
            periode_spd_monthly=cd["periode_spd_monthly"],
            periode_pnl=cd["periode_pnl"],
            kdtks=cd["kdtks"],
        )
        return Response(
            {
                "id": session.id,
                "region": session.region,
                "publish_date": session.publish_date.strftime("%Y-%m-%d"),
            },
            status=status.HTTP_201_CREATED,
        )


class IsSuperadminOnly(permissions.BasePermission):
    message = "Hanya SUPERADMIN yang dapat mengubah status aktif atau menghapus sesi War Room."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (
                getattr(user, "is_superadmin", False)
                or getattr(user, "role", None) == "SUPERADMIN"
            )
        )


class WarRoomSessionDetailAPIView(APIView):
    permission_classes = [IsSuperadminOnly]

    def patch(self, request, session_id: int):
        session = get_object_or_404(
            WarRoomPublishSession.objects.using("master_toko_db"),
            pk=session_id,
        )
        if "is_active" in request.data:
            raw_val = request.data.get("is_active")
            if isinstance(raw_val, bool):
                new_state = raw_val
            elif isinstance(raw_val, str) and raw_val.strip().lower() in ("true", "1", "yes"):
                new_state = True
            elif isinstance(raw_val, str) and raw_val.strip().lower() in ("false", "0", "no"):
                new_state = False
            else:
                return Response(
                    {"detail": "Nilai is_active harus boolean (true/false)."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            new_state = not session.is_active

        session.is_active = new_state
        session.save(using="master_toko_db", update_fields=["is_active"])
        return Response(
            {
                "id": session.id,
                "is_active": session.is_active,
                "detail": f"Sesi War Room #{session.id} {'diaktifkan' if session.is_active else 'dinonaktifkan'}.",
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, session_id: int):
        session = get_object_or_404(
            WarRoomPublishSession.objects.using("master_toko_db"),
            pk=session_id,
        )
        sid = session.id
        session.delete(using="master_toko_db")
        return Response(
            {"id": sid, "detail": f"Sesi War Room #{sid} berhasil dihapus."},
            status=status.HTTP_200_OK,
        )


class WarRoomActiveStoresAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(get_active_stores_for_user(request.user))


class WarRoomStoreDetailAPIView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.IsAuthenticated()]
        return [IsSuperadminOnly()]

    def get(self, request, store_id: int):
        store = get_object_or_404(
            WarRoomStore.objects.using("master_toko_db").select_related("branch_session__session"),
            pk=store_id,
        )
        bs = store.branch_session
        sess = bs.session
        return Response(
            {
                "id": store.id,
                "publish_date": sess.publish_date.strftime("%Y-%m-%d"),
                "region": sess.region,
                "cabang": bs.cabang,
                "kdtk": store.kdtk,
                "nama_toko": store.nama_toko,
                "tgl_go": store.tgl_go.strftime("%Y-%m-%d") if store.tgl_go else None,
                "spdrab": float(store.spdrab) if store.spdrab is not None else None,
                "spd": float(store.spd) if store.spd is not None else None,
                "pnl": float(store.pnl) if store.pnl is not None else None,
                "status": store.status,
                "evaluasi": store.evaluasi or "",
                "gps_bulan": store.gps_bulan,
                "nama_kompetitor": store.nama_kompetitor or "",
                "foto_toko_path": store.foto_toko_path or "",
                "foto_kompetitor_path": store.foto_kompetitor_path or "",
                "foto_toko_url": create_signed_photo_url(store.foto_toko_path),
                "foto_kompetitor_url": create_signed_photo_url(store.foto_kompetitor_path),
            }
        )

    def delete(self, request, store_id: int):
        store = get_object_or_404(
            WarRoomStore.objects.using("master_toko_db"),
            pk=store_id,
        )
        sid = store.id
        kdtk = store.kdtk
        store.delete(using="master_toko_db")
        return Response(
            {"id": sid, "kdtk": kdtk, "detail": f"Toko {kdtk} berhasil dihapus dari sesi War Room."},
            status=status.HTTP_200_OK,
        )


class WarRoomStoreSubmitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, store_id: int):
        store = get_object_or_404(
            WarRoomStore.objects.using("master_toko_db").select_related("branch_session__session"),
            pk=store_id,
        )
        ser = WarRoomStoreSubmitSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        cd = ser.validated_data
        updated = submit_war_room_store(
            store=store,
            user=request.user,
            evaluasi=cd.get("evaluasi", ""),
            gps_bulan=cd.get("gps_bulan"),
            nama_kompetitor=cd.get("nama_kompetitor", ""),
            jarak_kompetitor_m=cd.get("jarak_kompetitor_m"),
            est_spd_kompetitor=cd.get("est_spd_kompetitor"),
            foto_toko_file=request.FILES.get("foto_toko"),
            foto_kompetitor_file=request.FILES.get("foto_kompetitor"),
        )
        return Response({"id": updated.id, "kdtk": updated.kdtk, "status": updated.status})


class WarRoomBranchReleaseAPIView(APIView):
    permission_classes = [IsAdminOrSuperadmin]

    def post(self, request, branch_session_id: int):
        bs = get_object_or_404(
            WarRoomBranchSession.objects.using("master_toko_db"),
            pk=branch_session_id,
        )
        bs.status = WarRoomBranchSession.StatusChoices.RELEASED
        bs.released_by_nik = request.user.nik
        bs.released_at = timezone.now()
        bs.save(using="master_toko_db")
        return Response({"id": bs.id, "cabang": bs.cabang, "status": bs.status})


class WarRoomBranchExportPDFAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, branch_session_id: int):
        bs = get_object_or_404(
            WarRoomBranchSession.objects.using("master_toko_db").select_related("session"),
            pk=branch_session_id,
        )
        filename, content = export_war_room_branch_pdf(bs)
        resp = HttpResponse(content, content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{filename}"'
        return resp


class WarRoomBranchExportXLSXAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, branch_session_id: int):
        bs = get_object_or_404(
            WarRoomBranchSession.objects.using("master_toko_db").select_related("session"),
            pk=branch_session_id,
        )
        filename, content = export_war_room_branch_xlsx(bs)
        resp = HttpResponse(
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        resp["Content-Disposition"] = f'attachment; filename="{filename}"'
        return resp


class WarRoomStoreResetAPIView(APIView):
    """Reset inputan upload toko (khusus Superadmin) tanpa menghapus baris toko dari session."""
    permission_classes = [IsAuthenticated]

    def post(self, request, store_id: int):
        if not (request.user.is_superuser or getattr(request.user, "role", "").upper() == "SUPERADMIN"):
            return Response({"detail": "Hanya Superadmin yang dapat mereset data."}, status=status.HTTP_403_FORBIDDEN)

        store = get_object_or_404(WarRoomStore, pk=store_id)
        store.foto_toko_path = ""
        store.foto_kompetitor_path = ""
        store.nama_kompetitor = ""
        store.jarak_kompetitor_m = None
        store.est_spd_kompetitor = None
        if hasattr(store, "gps_bulan"):
            store.gps_bulan = None
        store.evaluasi = ""
        store.status = "PENDING"
        store.save()
        return Response({"detail": f"Data upload {store.kdtk} berhasil direset.", "id": store.id, "status": store.status})
