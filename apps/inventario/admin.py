from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import Area, Activo, HistorialTransferencia

@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'fecha_creacion')

@admin.register(Activo)
class ActivoAdmin(SimpleHistoryAdmin): # Usamos SimpleHistoryAdmin para ver la auditoría en el panel
    list_display = ('nombre', 'serial_principal', 'tipo', 'estado', 'area', 'codigo_qr')
    list_filter = ('area', 'estado', 'tipo')
    search_fields = ('nombre', 'serial_principal')

@admin.register(HistorialTransferencia)
class HistorialTransferenciaAdmin(admin.ModelAdmin):
    list_display = ('activo', 'area_origen', 'area_destino', 'usuario_transferencia', 'fecha_transferencia')