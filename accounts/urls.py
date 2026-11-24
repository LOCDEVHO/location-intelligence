from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('manage/', views.account_list, name='account_list'),
    path('manage/add/', views.account_create, name='account_create'),
    path('manage/<str:personnel_id>/edit/', views.account_edit, name='account_edit'),
    path('manage/<str:personnel_id>/toggle/', views.account_toggle_status, name='account_toggle'),
]