from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master_toko.services.store_directory import (
    get_store_detail_data,
    get_store_directory_data,
)


class StoreDirectoryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_store_directory_data(
            user=request.user,
            q=request.query_params.get("q", ""),
            sm=request.query_params.get("sm", ""),
            rlm=request.query_params.get("rlm", ""),
            locam=request.query_params.get("locam", ""),
            branch_id=request.query_params.get("branch_id", ""),
            status=request.query_params.get("status", ""),
            store_format=request.query_params.get("store_format", ""),
            store_type=request.query_params.get("store_type", ""),
            domain=request.query_params.get("domain", ""),
            is_current=request.query_params.get("is_current", "true"),
            page=request.query_params.get("page", 1),
            page_size=request.query_params.get("page_size", 20),
        )
        return Response(data)


class StoreDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, kdtk: str):
        data = get_store_detail_data(user=request.user, kdtk=kdtk)
        if data is None:
            return Response(
                {"detail": f"Toko dengan KDTK '{kdtk}' tidak ditemukan atau berada di luar hak akses Anda."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(data)
