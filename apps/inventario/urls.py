from django.urls import path
from . import views

urlpatterns = [
    path('activos/', views.ActivoListCreateView.as_view(), name='activo-list-create'),
    path('activos/transferir/', views.TransferenciaQRView.as_view(), name='activo-transferir-qr'),
    path('activos/dashboard/', views.DashboardView.as_view(), name='activo-dashboard'),
    path('activos/reporte-pdf/', views.ReportePDFView.as_view(), name='activo-reporte-pdf'),
    path('activos/graficas/', views.GraficasView.as_view(), name='activo-graficas'),
]