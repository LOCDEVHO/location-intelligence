from django.urls import path
from apps.accounts.api_views import (
    CurrentUserMeView,
    CustomTokenObtainPairView,
    CustomTokenRefreshView,
    UserDetailAPIView,
    UserListCreateAPIView,
)

urlpatterns = [
    path("auth/login/", CustomTokenObtainPairView.as_view(), name="api_login"),
    path("auth/refresh/", CustomTokenRefreshView.as_view(), name="api_refresh"),
    path("auth/me/", CurrentUserMeView.as_view(), name="api_me"),
    path("users/", UserListCreateAPIView.as_view(), name="api_user_list"),
    path("users/<int:nik>/", UserDetailAPIView.as_view(), name="api_user_detail"),
]
