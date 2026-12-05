import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DatabaseError, connections
from django.db.models import CharField, Q
from django.db.models.functions import Cast
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import User
from apps.accounts.permissions import IsSuperadmin
from apps.accounts.serializers import (
    AccountSettingsSerializer,
    CustomTokenObtainPairSerializer,
    UserAdminSerializer,
    UserProfileSerializer,
)

logger = logging.getLogger(__name__)
DEFAULT_RESET_PASSWORD = "LocIntel@2026"


def _raise_drf_validation_error(exc: DjangoValidationError):
    raise DRFValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages)


class CustomTokenObtainPairView(TokenObtainPairView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CustomTokenObtainPairSerializer


class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = [permissions.AllowAny]


class CurrentUserMeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)


class AccountSettingsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request):
        serializer = AccountSettingsSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        try:
            user = serializer.save()
        except DjangoValidationError as exc:
            _raise_drf_validation_error(exc)
        return Response(
            {
                "detail": "Pengaturan akun berhasil diperbarui.",
                "user": UserProfileSerializer(user).data,
            }
        )


class UserOptionsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperadmin]

    def get(self, request):
        managers = [
            {
                "nik": u.nik,
                "username": u.username,
                "full_name": u.full_name,
                "role": u.role,
            }
            for u in User.objects.filter(
                role__in=[
                    User.RoleChoices.SUPERADMIN,
                    User.RoleChoices.SM,
                    User.RoleChoices.RLM,
                    User.RoleChoices.LOCAM,
                ],
                is_active=True,
            ).order_by("role", "username")
        ]

        branches = []
        try:
            with connections["master_toko_db"].cursor() as cursor:
                cursor.execute("SELECT branch_id, name, region FROM public.branch ORDER BY branch_id ASC;")
                for b_id, b_name, region in cursor.fetchall():
                    clean_id = str(b_id).strip().upper()
                    branches.append({"branch_id": clean_id, "name": b_name, "region": region})
        except DatabaseError as exc:
            logger.warning("Fallback daftar cabang dari accounts_user karena master_toko_db gagal: %s", exc)
            for u in User.objects.filter(role=User.RoleChoices.CABANG).order_by("kode_cabang"):
                if u.kode_cabang:
                    branches.append({"branch_id": u.kode_cabang, "name": u.full_name, "region": ""})

        cabang_accounts = [
            {
                "nik": u.nik,
                "username": u.username,
                "kode_cabang": u.kode_cabang or u.username,
                "full_name": u.full_name,
                "manager_nik": u.manager_id,
                "manager_username": u.manager.username if u.manager else None,
            }
            for u in User.objects.filter(role=User.RoleChoices.CABANG, is_active=True)
            .select_related("manager")
            .order_by("kode_cabang", "username")
        ]

        roles = [{"value": val, "label": label} for val, label in User.RoleChoices.choices]

        return Response(
            {
                "roles": roles,
                "managers": managers,
                "branches": branches,
                "cabang_accounts": cabang_accounts,
            }
        )


class UserListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperadmin]
    serializer_class = UserAdminSerializer

    def get_queryset(self):
        qs = User.objects.select_related("manager").all()
        q = self.request.query_params.get("q", "").strip()
        role = self.request.query_params.get("role", "").strip()
        if q:
            qs = qs.annotate(nik_str=Cast("nik", output_field=CharField())).filter(
                Q(username__icontains=q)
                | Q(full_name__icontains=q)
                | Q(kode_cabang__icontains=q)
                | Q(nik_str__icontains=q)
            )
        if role:
            qs = qs.filter(role=role)
        return qs

    def perform_create(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as exc:
            _raise_drf_validation_error(exc)


class UserDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperadmin]
    serializer_class = UserAdminSerializer
    queryset = User.objects.select_related("manager").all()
    lookup_field = "nik"

    def perform_update(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as exc:
            _raise_drf_validation_error(exc)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.nik == request.user.nik:
            return Response(
                {"detail": "Anda tidak dapat menonaktifkan akun Anda sendiri."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.is_active = not instance.is_active
        try:
            instance.save(update_fields=["is_active"])
        except DjangoValidationError as exc:
            _raise_drf_validation_error(exc)
        return Response(UserAdminSerializer(instance).data)


class UserResetPasswordAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperadmin]

    def post(self, request, nik):
        target_user = get_object_or_404(User, nik=nik)
        target_user.set_password(DEFAULT_RESET_PASSWORD)
        try:
            target_user.save(update_fields=["password"])
        except DjangoValidationError as exc:
            _raise_drf_validation_error(exc)
        return Response(
            {
                "detail": f"Password akun '{target_user.username}' berhasil di-reset ke '{DEFAULT_RESET_PASSWORD}'.",
                "default_password": DEFAULT_RESET_PASSWORD,
            }
        )
