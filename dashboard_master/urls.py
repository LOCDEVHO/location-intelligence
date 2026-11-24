# from django.urls import path
# from . import views

# app_name = 'dashboard_master'

# urlpatterns = [
#     path('', views.dashboard_overview, name='overview'),

#     # Admin Portal Routes
#     path('manage/', views.admin_portal, name='admin_portal'),
#     path('manage/stores/add/', views.admin_store_create, name='admin_store_create'),
#     path('manage/stores/<str:kdtk>/edit/', views.admin_store_edit, name='admin_store_edit'),
#     path('manage/accounts/add/', views.admin_account_create, name='admin_account_create'),
#     path('manage/accounts/<str:personnel_id>/edit/', views.admin_account_edit, name='admin_account_edit'),
#     path('manage/accounts/<str:personnel_id>/toggle/', views.admin_account_toggle_status, name='admin_account_toggle'),
# ]

from django.urls import path
from . import views

app_name = 'dashboard_master'

urlpatterns = [
    path('', views.dashboard_overview, name='overview'),
    path('stores/manage/', views.admin_store_list, name='store_list'),
    path('stores/manage/add/', views.admin_store_create, name='store_create'),
    path('stores/manage/<str:kdtk>/edit/', views.admin_store_edit, name='store_edit'),
]