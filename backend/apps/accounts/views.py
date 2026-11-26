from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from apps.accounts.forms import UserAccountForm
from apps.accounts.mixins import SuperadminRequiredMixin
from apps.accounts.models import User

from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.accounts.forms import AccountSettingsForm

class CustomLoginView(LoginView):
    template_name = "auth/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        remember_me = self.request.POST.get("remember_me")
        response = super().form_valid(form)
        if not remember_me:
            # Sesi berakhir saat browser ditutup jika Remember Me tidak dicentang
            self.request.session.set_expiry(0)
        return response


class CustomLogoutView(LogoutView):
    next_page = reverse_lazy("accounts:login")


class UserListView(SuperadminRequiredMixin, ListView):
    model = User
    template_name = "accounts/user_list.html"
    context_object_name = "users"
    paginate_by = 25

    def get_queryset(self):
        qs = User.objects.select_related("manager").all()
        q = self.request.GET.get("q", "").strip()
        role_filter = self.request.GET.get("role", "").strip()

        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(full_name__icontains=q)
                | Q(kode_cabang__icontains=q)
                | Q(nik__icontains=q)
            )
        if role_filter:
            qs = qs.filter(role=role_filter)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["role_choices"] = User.RoleChoices.choices
        ctx["selected_role"] = self.request.GET.get("role", "")
        ctx["search_query"] = self.request.GET.get("q", "")
        ctx["total_users"] = User.objects.count()
        return ctx


class UserCreateView(SuperadminRequiredMixin, CreateView):
    model = User
    form_class = UserAccountForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Tambah Akun Baru"
        ctx["submit_label"] = "Simpan Akun"
        return ctx

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Akun '{self.object.username}' (NIK: {self.object.nik}) berhasil dibuat.")
        return response


class UserUpdateView(SuperadminRequiredMixin, UpdateView):
    model = User
    form_class = UserAccountForm
    template_name = "accounts/user_form.html"
    pk_url_kwarg = "nik"
    success_url = reverse_lazy("accounts:user_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Edit Akun: {self.object.username}"
        ctx["submit_label"] = "Perbarui Akun"
        return ctx

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Data akun '{self.object.username}' berhasil diperbarui.")
        return response


class UserToggleActiveView(SuperadminRequiredMixin, View):
    """Mengaktifkan / menonaktifkan akun (soft-delete aman tanpa merusak audit trail)."""

    def post(self, request, nik):
        target_user = get_object_or_404(User, nik=nik)
        if target_user.nik == request.user.nik:
            messages.error(request, "Anda tidak dapat menonaktifkan akun Anda sendiri.")
            return redirect("accounts:user_list")

        target_user.is_active = not target_user.is_active
        target_user.save()
        status_text = "diaktifkan kembali" if target_user.is_active else "dinonaktifkan"
        messages.success(request, f"Akun '{target_user.username}' berhasil {status_text}.")
        return redirect("accounts:user_list")

class AccountSettingsView(LoginRequiredMixin, UpdateView):
    """Halaman Account Settings mandiri (hanya bisa ubah Nama Lengkap & Password sendiri)."""

    model = User
    form_class = AccountSettingsForm
    template_name = "accounts/settings.html"
    success_url = reverse_lazy("accounts:settings")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        password_changed = bool(form.cleaned_data.get("new_password1"))
        response = super().form_valid(form)
        if password_changed:
            update_session_auth_hash(self.request, self.object)
            messages.success(self.request, "Nama profil dan password Anda berhasil diperbarui.")
        else:
            messages.success(self.request, "Nama profil Anda berhasil diperbarui.")
        return response