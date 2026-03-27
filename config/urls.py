from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Rutas de Autenticación JWT
    path('api/auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Rutas de nuestras aplicaciones
    path('api/inventario/', include('apps.inventario.urls')),
    path('api/users/', include('apps.users.urls')),

    # --- RUTAS DE DOCUMENTACIÓN SWAGGER ---
    # 1. Genera el archivo JSON/YAML estructural
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    # 2. La Interfaz Gráfica interactiva (El manual visual)
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]