from django.urls import path
from apps.accounts.api_views import (
    AccountSettingsAPIView,
    CurrentUserMeView,
    CustomTokenObtainPairView,
    CustomTokenRefreshView,
    UserDetailAPIView,
    UserListCreateAPIView,
    UserOptionsAPIView,
    UserResetPasswordAPIView,
)

urlpatterns = [
    path("auth/login/", CustomTokenObtainPairView.as_view(), name="api_login"),
    path("auth/refresh/", CustomTokenRefreshView.as_view(), name="api_refresh"),
    path("auth/me/", CurrentUserMeView.as_view(), name="api_me"),
    path("auth/settings/", AccountSettingsAPIView.as_view(), name="api_settings"),
    path("users/", UserListCreateAPIView.as_view(), name="api_user_list"),
    path("users/options/", UserOptionsAPIView.as_view(), name="api_user_options"),
    path("users/<int:nik>/", UserDetailAPIView.as_view(), name="api_user_detail"),
    path("users/<int:nik>/reset-password/", UserResetPasswordAPIView.as_view(), name="api_user_reset_password"),
]
