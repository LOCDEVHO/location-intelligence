from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class SuperadminRequiredMixin(LoginRequiredMixin):
    """Membatasi akses view hanya untuk role SUPERADMIN."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_superadmin:
            raise PermissionDenied("Hanya Superadmin yang memiliki akses ke halaman ini.")
        return super().dispatch(request, *args, **kwargs)


class AdminOrSuperadminRequiredMixin(LoginRequiredMixin):
    """Membatasi akses tulis (Create/Update/Delete) hanya untuk SUPERADMIN dan ADMIN."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not (request.user.is_superadmin or request.user.is_admin):
            raise PermissionDenied("Akun Viewer hanya memiliki akses lihat (Read-Only).")
        return super().dispatch(request, *args, **kwargs)