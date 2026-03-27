from rest_framework import generics, views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.shortcuts import get_object_or_404
from .models import Activo, Area, HistorialTransferencia
from .serializers import ActivoSerializer
from django.db.models import Count
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone
import weasyprint
from datetime import datetime
from rest_framework.exceptions import ValidationError

# 1. Vista de Listado y Creación (Con Multi-tenancia inyectada)
class ActivoListCreateView(generics.ListCreateAPIView):
    serializer_class = ActivoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Sobrescribe el método get_queryset para filtrar dinámicamente.
        """
        user = self.request.user
        # SuperAdmin y SuperUser ven todo el inventario
        if user.rol in ['SUPERADMIN', 'SUPERUSER']:
            return Activo.objects.all().select_related('area')
            
        # Líderes y Empleados solo ven los activos de su área asignada
        if user.area:
            return Activo.objects.filter(area=user.area).select_related('area')
            
        # Si un usuario extrañamente no tiene área y no es superadmin, no ve nada
        return Activo.objects.none()

    def perform_create(self, serializer):
        """
        Lógica de inyección automática de dependencias (Área).
        - Líderes: Heredan el área automáticamente, el Front-end no necesita enviarla.
        - Super Admins: Se les obliga a especificar a qué área va el equipo.
        """
        user = self.request.user
        
        # 1. Lógica para el Jefe de Área o Empleado
        if user.rol in ['LIDER', 'EMPLEADO']:
            if not user.area:
                raise ValidationError({"error": "Fallo crítico: Tu usuario no tiene un área asignada en el sistema para heredar."})
            
            # Guardamos inyectando automáticamente el área del usuario
            # Ignoramos por completo si el Front-end intentó enviar un área distinta
            serializer.save(area=user.area)
            
        # 2. Lógica para el Super Administrador o Desarrollador
        else:
            # Como son los jefes globales, ellos SÍ deben indicar a dónde va el equipo
            if 'area' not in serializer.validated_data:
                raise ValidationError({
                    "area": "Como Super Administrador, es obligatorio especificar el ID del área a la que se asignará este activo."
                })
                
            serializer.save()


# 2. Vista de Transferencia mediante Código QR (Lógica Transaccional)
class TransferenciaQRView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        codigo_qr = request.data.get('codigo_qr')
        tipo_movimiento = request.data.get('tipo_movimiento', 'DEFINITIVA') # Por defecto es definitiva
        observaciones = request.data.get('observaciones', '') # Descripción breve
        usuario = request.user

        # ... (Mantén tus validaciones anteriores de codigo_qr y usuario.area) ...

        activo = get_object_or_404(Activo, codigo_qr=codigo_qr)

        if activo.area == usuario.area:
            return Response({'mensaje': 'Este equipo ya pertenece a tu inventario.'}, status=status.HTTP_400_BAD_REQUEST)

        area_origen_anterior = activo.area

        try:
            with transaction.atomic():
                activo.area = usuario.area
                activo.save()

                # Guardamos el historial con los nuevos campos
                HistorialTransferencia.objects.create(
                    activo=activo,
                    area_origen=area_origen_anterior,
                    area_destino=usuario.area,
                    usuario_transferencia=usuario,
                    tipo_movimiento=tipo_movimiento,
                    observaciones=observaciones
                )
                
            return Response({
                'mensaje': f'{tipo_movimiento.capitalize()} registrada exitosamente.',
                'activo': activo.nombre,
                'nueva_area': usuario.area.nombre
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': f'Fallo crítico: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DashboardView(views.APIView):
    """
    Vista estratégica para alimentar la pantalla principal (Dashboard) del frontend.
    Retorna conteos generales y la data crítica para las alertas de equipos dañados.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        
        # 1. Aplicamos nuestra multi-tenancia lógica (Aislamiento de Datos)
        if user.rol in ['SUPERADMIN', 'SUPERUSER']:
            activos_base = Activo.objects.all()
        elif user.area:
            activos_base = Activo.objects.filter(area=user.area)
        else:
            activos_base = Activo.objects.none()

        # 2. Cálculos de alto rendimiento (Agrupación en Base de Datos)
        total_activos = activos_base.count()
        
        # Esto genera un array de objetos tipo: [{'estado': 'OPERATIVO', 'cantidad': 15}, ...]
        estadisticas_estado = activos_base.values('estado').annotate(cantidad=Count('estado'))

        # 3. EL REQUERIMIENTO DE ALERTA: Filtramos solo los dañados
        # Solo enviamos los campos necesarios (optimización de red)
        equipos_danados = activos_base.filter(estado='DANADO').values(
            'codigo_qr', 'nombre', 'serial_principal', 'area__nombre'
        )

        return Response({
            'resumen': {
                'total': total_activos,
                'por_estado': estadisticas_estado
            },
            'alertas': {
                'total_danados': equipos_danados.count(),
                # El frontend iterará sobre esta lista para mostrar los Pop-ups o Cards rojas al líder de área
                'equipos_danados': list(equipos_danados) 
            }
        }, status=status.HTTP_200_OK)

from datetime import datetime
# ... tus otras importaciones ...

class ReportePDFView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        
        # 1. Capturamos los filtros de semana desde la URL (si existen)
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')

        # 2. Base de la consulta (Multi-tenancia)
        if user.rol in ['SUPERADMIN', 'SUPERUSER']:
            activos = Activo.objects.all().select_related('area')
            nombre_area = "Global de la Direccion de Tecnologia y Sistematizacion de Procesos"
        elif user.area:
            activos = Activo.objects.filter(area=user.area)
            nombre_area = user.area.nombre
        else:
            return Response({"error": "No tiene área asignada."}, status=status.HTTP_403_FORBIDDEN)

        # 3. APLICAMOS EL FILTRO DE SEMANA (Si el usuario lo solicitó)
        if fecha_inicio and fecha_fin:
            try:
                # Convertimos los strings a fechas reales
                inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                fin = datetime.strptime(fecha_fin, '%Y-%m-%d')
                
                # Filtramos los equipos que fueron registrados O actualizados en esa semana
                activos = activos.filter(ultima_actualizacion__range=[inicio, fin])
                rango_fechas_str = f"Semana del {inicio.strftime('%d/%m/%Y')} al {fin.strftime('%d/%m/%Y')}"
            except ValueError:
                return Response({"error": "Formato de fecha inválido. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            rango_fechas_str = "Histórico Completo (Hasta la fecha)"

        # Ordenamos estricto para el agrupamiento en el HTML
        activos = activos.order_by('area__nombre', 'tipo', 'nombre')

        context = {
            'activos': activos,
            'nombre_area': nombre_area,
            'rango_fechas': rango_fechas_str, # Enviamos el rango al PDF
            'fecha': timezone.now(),
            'usuario': user.get_full_name() or user.username
        }

        # ... (El resto del código de WeasyPrint queda exactamente igual) ...
        html_string = render_to_string('inventario/reporte_pdf.html', context)
        pdf_file = weasyprint.HTML(string=html_string).write_pdf()
        
        response = HttpResponse(pdf_file, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="reporte_{nombre_area.replace(" ", "_")}.pdf"'
        return response

class GraficasView(views.APIView):
    """
    Provee la data estructurada para que el frontend dibuje las gráficas.
    Respeta la multi-tenancia: 
    - Jefes/Devs ven métricas de todas las áreas.
    - Líderes ven métricas exclusivas de su área.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        data_graficas = {}

        # 1. Base de la consulta (Multi-tenancia)
        if user.rol in ['SUPERADMIN', 'SUPERUSER']:
            activos_base = Activo.objects.all()
            
            # Gráfica EXCLUSIVA para Super Usuarios: Cantidad de equipos por Departamento/Área
            data_graficas['activos_por_area'] = activos_base.values('area__nombre').annotate(
                total=Count('id')
            ).order_by('-total')
            
        elif user.area:
            activos_base = Activo.objects.filter(area=user.area)
        else:
            return Response({"error": "Sin área asignada."}, status=status.HTTP_403_FORBIDDEN)

        # 2. Gráficas generales (Para todos)
        
        # Gráfica de Pastel: Estado de los equipos (Operativos vs Dañados)
        data_graficas['estado_equipos'] = activos_base.values('estado').annotate(
            total=Count('id')
        )

        # Gráfica de Barras: Tipo de Activo (Hardware vs Software)
        data_graficas['tipo_activos'] = activos_base.values('tipo').annotate(
            total=Count('id')
        )

        return Response(data_graficas, status=status.HTTP_200_OK)