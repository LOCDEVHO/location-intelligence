from django.urls import path
from apps.reports.api_views import (
    NsaInvestmentExportPdfAPIView,
    NsaInvestmentExportXlsxAPIView,
    NsaInvestmentSetupOptionsAPIView,
    NsaSessionCategoryRecapAPIView,
    NsaSessionDetailAPIView,
    NsaSessionExportCsvAPIView,
    NsaSessionExportPdfAPIView,
    NsaSessionExportXlsxAPIView,
    NsaSessionListPublishAPIView,
    NsaSetupOptionsAPIView,
    NsaUnderCategoryDetailAPIView,
    NsaUnderCategoryListCreateAPIView,
    NsaUnderStoreListUpdateAPIView,
)

urlpatterns = [
    path("nsa/categories/", NsaUnderCategoryListCreateAPIView.as_view(), name="api_nsa_category_list"),
    path("nsa/categories/<int:pk>/", NsaUnderCategoryDetailAPIView.as_view(), name="api_nsa_category_detail"),
    path("nsa/setup-options/", NsaSetupOptionsAPIView.as_view(), name="api_nsa_setup_options"),
    path("nsa/sessions/", NsaSessionListPublishAPIView.as_view(), name="api_nsa_session_list_publish"),
    path("nsa/sessions/<int:session_id>/", NsaSessionDetailAPIView.as_view(), name="api_nsa_session_detail"),
    path("nsa/sessions/<int:session_id>/category-recap/", NsaSessionCategoryRecapAPIView.as_view(), name="api_nsa_category_recap"),
    path("nsa/sessions/<int:session_id>/export-csv/", NsaSessionExportCsvAPIView.as_view(), name="api_nsa_export_csv"),
    path("nsa/sessions/<int:session_id>/export-xlsx/", NsaSessionExportXlsxAPIView.as_view(), name="api_nsa_export_xlsx"),
    path("nsa/sessions/<int:session_id>/export-pdf/", NsaSessionExportPdfAPIView.as_view(), name="api_nsa_export_pdf"),
    path("nsa/under-stores/", NsaUnderStoreListUpdateAPIView.as_view(), name="api_nsa_under_stores"),
    path("nsa/investment/setup-options/", NsaInvestmentSetupOptionsAPIView.as_view(), name="api_nsa_investment_setup_options"),
    path("nsa/investment/export-xlsx/", NsaInvestmentExportXlsxAPIView.as_view(), name="api_nsa_investment_export_xlsx"),
    path("nsa/investment/export-pdf/", NsaInvestmentExportPdfAPIView.as_view(), name="api_nsa_investment_export_pdf"),
]
