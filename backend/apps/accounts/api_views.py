from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import User
from apps.accounts.permissions import IsSuperadmin
from apps.accounts.serializers import (
    CustomTokenObtainPairSerializer,
    UserAdminSerializer,
    UserProfileSerializer,
)


class CustomTokenObtainPairView(TokenObtainPairView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CustomTokenObtainPairSerializer


class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = [permissions.AllowAny]


class CurrentUserMeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)


class UserListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperadmin]
    serializer_class = UserAdminSerializer

    def get_queryset(self):
        qs = User.objects.select_related("manager").all()
        q = self.request.query_params.get("q", "").strip()
        role = self.request.query_params.get("role", "").strip()
        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(full_name__icontains=q)
                | Q(kode_cabang__icontains=q)
                | Q(nik__icontains=q)
            )
        if role:
            qs = qs.filter(role=role)
        return qs


class UserDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperadmin]
    serializer_class = UserAdminSerializer
    queryset = User.objects.select_related("manager").all()
    lookup_field = "nik"

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.nik == request.user.nik:
            return Response(
                {"detail": "Anda tidak dapat menonaktifkan akun Anda sendiri."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.is_active = not instance.is_active
        instance.save()
        return Response(UserAdminSerializer(instance).data)
