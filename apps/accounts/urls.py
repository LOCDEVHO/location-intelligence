from django.urls import path
from apps.accounts import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.CustomLoginView.as_view(), name="login"),
    path("logout/", views.CustomLogoutView.as_view(), name="logout"),
    path("settings/", views.AccountSettingsView.as_view(), name="settings"),
    path("users/", views.UserListView.as_view(), name="user_list"),
    path("users/create/", views.UserCreateView.as_view(), name="user_create"),
    path("users/<int:nik>/edit/", views.UserUpdateView.as_view(), name="user_edit"),
    path("users/<int:nik>/toggle-active/", views.UserToggleActiveView.as_view(), name="user_toggle_active"),
]