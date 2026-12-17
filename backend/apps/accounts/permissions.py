from rest_framework.permissions import BasePermission


class IsSuperadmin(BasePermission):
    """Hanya mengizinkan Superadmin (untuk API Master Akun)."""

    message = "Hanya Superadmin yang diizinkan mengakses endpoint ini."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superadmin)


class IsAdminOrSuperadmin(BasePermission):
    """Mengizinkan Superadmin dan Admin (untuk endpoint tulis Master Toko & Buka Toko)."""

    message = "Akun Anda tidak memiliki izin untuk mengakses atau mengubah data ini."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superadmin or request.user.is_admin)
        )


class IsCabangOrAdminOrSuperadmin(BasePermission):
    """Mengizinkan Superadmin, Admin, dan Cabang (khusus pengelolaan Edit Master Toko & Lease)."""

    message = "Hanya Superadmin, Admin, atau Cabang yang diizinkan mengakses fitur Edit Master Toko."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return bool(user.is_superadmin or user.is_admin or user.role == user.RoleChoices.CABANG)

class IsLocamOrSuperadmin(BasePermission):
    """Mengizinkan Superadmin dan LOCAM (khusus review & approval Edit Master Toko)."""

    message = "Hanya LOCAM atau Superadmin yang diizinkan mengakses endpoint approval ini."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return bool(user.is_superadmin or user.role == user.RoleChoices.LOCAM)
