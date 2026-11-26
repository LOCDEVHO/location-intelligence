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
        data = super().validate(attrs)
        data["user"] = UserProfileSerializer(self.user).data
        return data


class UserAdminSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    manager_username = serializers.CharField(source="manager.username", read_only=True, default=None)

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
        ]

    def create(self, validated_data):
        password = validated_data.pop("password", None) or "LocIntel@2026"
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance
