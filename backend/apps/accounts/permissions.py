from rest_framework.permissions import BasePermission


class IsSuperadmin(BasePermission):
    """Hanya mengizinkan Superadmin (untuk API Master Akun)."""

    message = "Hanya Superadmin yang diizinkan mengakses endpoint ini."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superadmin)


class IsAdminOrSuperadmin(BasePermission):
    """Mengizinkan Superadmin dan Admin (untuk endpoint tulis Master Toko & Buka Toko)."""

    message = "Akun Viewer tidak memiliki izin untuk mengubah data."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superadmin or request.user.is_admin)
        )