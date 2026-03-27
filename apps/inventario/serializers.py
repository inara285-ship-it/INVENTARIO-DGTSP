from rest_framework import serializers
from .models import Area, Activo, HistorialTransferencia

class AreaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Area
        fields = '__all__'

class ActivoSerializer(serializers.ModelSerializer):
    area_nombre = serializers.CharField(source='area.nombre', read_only=True)
    
    # MAGIA SENIOR: Le decimos a DRF que no exija este campo en el JSON del Front-end
    area = serializers.PrimaryKeyRelatedField(queryset=Area.objects.all(), required=False)
    
    class Meta:
        model = Activo
        fields = [
            'id', 'codigo_qr', 'nombre', 'serial_principal', 'marca', 
            'tipo', 'estado', 'area', 'area_nombre', 'fecha_registro'
        ]
        read_only_fields = ['codigo_qr', 'fecha_registro']

class HistorialTransferenciaSerializer(serializers.ModelSerializer):
    activo_nombre = serializers.CharField(source='activo.nombre', read_only=True)
    area_origen_nombre = serializers.CharField(source='area_origen.nombre', read_only=True)
    area_destino_nombre = serializers.CharField(source='area_destino.nombre', read_only=True)
    usuario_nombre = serializers.CharField(source='usuario_transferencia.get_full_name', read_only=True)

    class Meta:
        model = HistorialTransferencia
        fields = '__all__'