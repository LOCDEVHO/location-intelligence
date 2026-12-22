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


class WarRoomActiveStoresAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(get_active_stores_for_user(request.user))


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
