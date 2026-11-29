from django.urls import path
from apps.master_toko.api_views import StoreDetailAPIView, StoreDirectoryAPIView

urlpatterns = [
    path("stores/", StoreDirectoryAPIView.as_view(), name="api_store_directory"),
    path("stores/<str:kdtk>/", StoreDetailAPIView.as_view(), name="api_store_detail"),
]
