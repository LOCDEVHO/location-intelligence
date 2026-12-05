from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from apps.accounts.models import User


class UserProfileSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    manager_username = serializers.CharField(source="manager.username", read_only=True, default=None)
    manager_name = serializers.CharField(source="manager.full_name", read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            "nik",
            "username",
            "full_name",
            "email",
            "role",
            "role_display",
            "manager",
            "manager_username",
            "manager_name",
            "kode_cabang",
            "assigned_branches",
            "abilities",
            "is_active",
            "is_superadmin",
            "is_admin",
            "is_viewer",
        ]
        read_only_fields = ["is_superadmin", "is_admin", "is_viewer"]


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        token["role"] = user.role
        token["kode_cabang"] = user.kode_cabang
        return token

    def validate(self, attrs):
        raw_login = (attrs.get(self.username_field) or "").strip()
        if raw_login.isdigit() and len(raw_login) == 10:
            matched_user = User.objects.filter(nik=int(raw_login)).first()
            if matched_user:
                attrs[self.username_field] = matched_user.username
        data = super().validate(attrs)
        data["user"] = UserProfileSerializer(self.user).data
        return data


class UserAdminSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    manager_username = serializers.CharField(source="manager.username", read_only=True, default=None)
    # Kontrak frontend UsersPage.tsx:
    # - assigned_branches (write_only list[int]) -> NIK cabang bawahan untuk role LOCAM (key internal: locam_branch_niks)
    # - assigned_branch_niks (read_only list[int]) -> NIK cabang bawahan untuk role LOCAM
    # - ho_assigned_branches (read/write list[str]) -> Kode cabang scope untuk role HO (key model: assigned_branches)
    assigned_branches = serializers.ListField(
        child=serializers.IntegerField(),
        source="locam_branch_niks",
        required=False,
        default=None,
        write_only=True,
    )
    assigned_branch_niks = serializers.SerializerMethodField(read_only=True)
    ho_assigned_branches = serializers.ListField(
        child=serializers.CharField(),
        source="assigned_branches",
        required=False,
    )

    class Meta:
        model = User
        fields = [
            "nik",
            "username",
            "full_name",
            "email",
            "role",
            "role_display",
            "manager",
            "manager_username",
            "kode_cabang",
            "abilities",
            "is_active",
            "password",
            "assigned_branches",
            "assigned_branch_niks",
            "ho_assigned_branches",
        ]

    def get_assigned_branch_niks(self, obj):
        if obj.role != User.RoleChoices.LOCAM:
            return []
        return list(
            User.objects.filter(role=User.RoleChoices.CABANG, manager=obj).values_list("nik", flat=True)
        )

    def _sync_locam_branches(self, user, branch_niks):
        if user.role != User.RoleChoices.LOCAM or branch_niks is None:
            return
        selected_niks = set(branch_niks)
        for old_branch in User.objects.filter(role=User.RoleChoices.CABANG, manager=user).exclude(
            nik__in=selected_niks
        ):
            old_branch.manager = None
            old_branch.save()
        for branch_acc in User.objects.filter(role=User.RoleChoices.CABANG, nik__in=selected_niks):
            if branch_acc.manager_id != user.nik:
                branch_acc.manager = user
                branch_acc.save()

    def create(self, validated_data):
        password = validated_data.pop("password", None) or "LocIntel@2026"
        locam_branch_niks = validated_data.pop("locam_branch_niks", None)
        if validated_data.get("role") != User.RoleChoices.HO:
            validated_data["assigned_branches"] = []
        with transaction.atomic(using="master_toko_db"):
            user = User(**validated_data)
            user.is_superuser = user.role == User.RoleChoices.SUPERADMIN
            user.is_staff = user.role == User.RoleChoices.SUPERADMIN
            user.set_password(password)
            user.save()
            self._sync_locam_branches(user, locam_branch_niks)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        locam_branch_niks = validated_data.pop("locam_branch_niks", None)
        target_role = validated_data.get("role", instance.role)
        if target_role != User.RoleChoices.HO:
            validated_data["assigned_branches"] = []
        with transaction.atomic(using="master_toko_db"):
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.is_superuser = instance.role == User.RoleChoices.SUPERADMIN
            instance.is_staff = instance.role == User.RoleChoices.SUPERADMIN
            if password:
                instance.set_password(password)
            instance.save()
            self._sync_locam_branches(instance, locam_branch_niks)
        return instance


class AccountSettingsSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    old_password = serializers.CharField(required=False, allow_blank=True, write_only=True)
    new_password1 = serializers.CharField(required=False, allow_blank=True, write_only=True)
    new_password2 = serializers.CharField(required=False, allow_blank=True, write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        old_pw = attrs.get("old_password", "")
        new_pw1 = attrs.get("new_password1", "")
        new_pw2 = attrs.get("new_password2", "")

        if any([old_pw, new_pw1, new_pw2]):
            if not old_pw:
                raise serializers.ValidationError({"old_password": "Password saat ini wajib diisi."})
            if not user.check_password(old_pw):
                raise serializers.ValidationError({"old_password": "Password saat ini tidak sesuai."})
            if not new_pw1:
                raise serializers.ValidationError({"new_password1": "Password baru wajib diisi."})
            if new_pw1 != new_pw2:
                raise serializers.ValidationError({"new_password2": "Konfirmasi password baru tidak cocok."})
            try:
                password_validation.validate_password(new_pw1, user)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"new_password1": list(exc.messages)})
        return attrs

    def save(self):
        user = self.context["request"].user
        update_fields = []
        if "full_name" in self.validated_data:
            user.full_name = (self.validated_data["full_name"] or "").strip()
            update_fields.append("full_name")
        new_pw1 = self.validated_data.get("new_password1")
        if new_pw1:
            user.set_password(new_pw1)
            update_fields.append("password")
        if update_fields:
            user.save(update_fields=update_fields)
        return user
