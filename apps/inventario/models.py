import uuid
from django.db import models
from django.conf import settings
from simple_history.models import HistoricalRecords

class Area(models.Model):
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre del Área")
    descripcion = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Área"
        verbose_name_plural = "Áreas"
        ordering = ['nombre']

    def __str__(self):
        return self.nombre

class Activo(models.Model):
    TIPO_CHOICES = (
        ('HARDWARE', 'Equipo Físico (Hardware)'),
        ('SOFTWARE', 'Licencia/Programa (Software)'),
    )
    ESTADO_CHOICES = (
        ('OPERATIVO', 'Operativo'),
        ('DANADO', 'Dañado'),
        ('REPARACION', 'En Reparación'),
        ('DESINCORPORADO', 'Desincorporado'),
    )

    # Identificador único inmutable para el código QR
    codigo_qr = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    
    # Datos compuestos del activo
    nombre = models.CharField(max_length=150, verbose_name="Nombre / Descripción del Activo")
    serial_principal = models.CharField(max_length=100, unique=True, blank=True, null=True)
    marca = models.CharField(max_length=100, blank=True, null=True)
    
    # Clasificación y Estado
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='HARDWARE')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='OPERATIVO')
    
    # Clave foránea para la Multi-tenancia
    area = models.ForeignKey(Area, on_delete=models.PROTECT, related_name='activos_asignados')
    
    fecha_registro = models.DateTimeField(auto_now_add=True)
    ultima_actualizacion = models.DateTimeField(auto_now=True)

    # Auditoría automática de cambios en el activo
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Activo"
        verbose_name_plural = "Activos"
        # Índice compuesto para acelerar las consultas por área y estado
        indexes = [
            models.Index(fields=['area', 'estado']),
        ]

    def __str__(self):
        return f"{self.nombre} - {self.codigo_qr}"
    @property
    def resumen_modificacion(self):
        """
        Calcula dinámicamente la última acción realizada sobre el activo
        para mostrarla en los reportes.
        """
        # Buscamos la última transferencia o préstamo
        ultima_transf = self.transferencias.order_by('-fecha_transferencia').first()
        
        if ultima_transf:
            fecha_str = ultima_transf.fecha_transferencia.strftime("%d/%m/%Y %I:%M %p")
            obs = ultima_transf.observaciones if ultima_transf.observaciones else 'Sin observaciones'
            return f"{fecha_str} - {ultima_transf.get_tipo_movimiento_display()} a {ultima_transf.area_destino.nombre} | Obs: {obs}"
        
        # Si no hay transferencias, mostramos cuándo se agregó o su estado actual
        fecha_str = self.fecha_registro.strftime("%d/%m/%Y %I:%M %p")
        return f"{fecha_str} - Agregado al sistema | Estado actual: {self.get_estado_display()}"

class HistorialTransferencia(models.Model):
    TIPO_MOVIMIENTO_CHOICES = (
        ('DEFINITIVA', 'Transferencia Definitiva'),
        ('PRESTAMO', 'Préstamo de Equipo'),
    )

    activo = models.ForeignKey(Activo, on_delete=models.CASCADE, related_name='transferencias')
    area_origen = models.ForeignKey(Area, on_delete=models.PROTECT, related_name='transferencias_salientes')
    area_destino = models.ForeignKey(Area, on_delete=models.PROTECT, related_name='transferencias_entrantes')
    usuario_transferencia = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.PROTECT, 
        verbose_name="Transferido por"
    )
    
    # NUEVOS CAMPOS AÑADIDOS
    tipo_movimiento = models.CharField(max_length=20, choices=TIPO_MOVIMIENTO_CHOICES, default='DEFINITIVA')
    observaciones = models.TextField(blank=True, null=True, verbose_name="Descripción breve / Observaciones")
    
    fecha_transferencia = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Historial de Transferencia"
        verbose_name_plural = "Historiales de Transferencias"
        ordering = ['-fecha_transferencia']

    def __str__(self):
        return f"[{self.get_tipo_movimiento_display()}] {self.activo.nombre}: {self.area_origen.nombre} -> {self.area_destino.nombre}"