from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from .models import CustomUser
from .serializers import UserSerializer
from django.core.mail import send_mail
from django.conf import settings

class UserListCreateView(generics.ListCreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Aislamiento de Datos (Multi-tenancia) para la visualización de usuarios.
        """
        user = self.request.user
        
        # SuperAdmin y SuperUser ven a todos los usuarios de la gobernación
        if user.rol in ['SUPERADMIN', 'SUPERUSER']:
            return CustomUser.objects.all().select_related('area')
            
        # El Líder de Área solo ve a los empleados de su propio departamento
        if user.rol == 'LIDER' and user.area:
            return CustomUser.objects.filter(area=user.area).select_related('area')
            
        # Un empleado operativo no debería estar viendo la lista de usuarios, le devolvemos nada
        return CustomUser.objects.none()

    # 👇 AHORA SÍ, CORRECTAMENTE ADENTRO DE LA CLASE 👇
    def perform_create(self, serializer):
        creator = self.request.user
        rol_a_crear = serializer.validated_data.get('rol')
        area_asignada = serializer.validated_data.get('area')
        
        # 1. EL PASE LIBRE: Añadimos a SUPERUSER a la lista de autorizados
        if creator.rol not in ['SUPERADMIN', 'SUPERUSER', 'LIDER']:
            raise PermissionDenied("No tienes autorización para crear usuarios.")
            
        # 2. REGLA DE ORO PARA ENTES MAESTROS: Si crean mortales, deben decir dónde van
        if creator.rol in ['SUPERADMIN', 'SUPERUSER'] and rol_a_crear in ['LIDER', 'EMPLEADO'] and not area_asignada:
            raise PermissionDenied("Como ente maestro, debes asignar un Área obligatoriamente al crear un Líder o Empleado.")
            
        # 3. REGLA DEL LÍDER: Solo crea empleados para su propia área
        if creator.rol == 'LIDER':
            if rol_a_crear != 'EMPLEADO':
                raise PermissionDenied("Los Líderes de Área solo pueden registrar Empleados Operativos.")
            # Forzamos que el empleado nazca en el área del líder
            serializer.validated_data['area'] = creator.area 

        # --- Guardado y Lógica de Correo ---
        nuevo_usuario = serializer.save()

        # Capturamos los datos
        raw_password = self.request.data.get('password')
        
        if raw_password and nuevo_usuario.email:
            credencial_login = nuevo_usuario.username if nuevo_usuario.rol in ['SUPERADMIN', 'SUPERUSER'] else nuevo_usuario.cedula
            
            asunto = "Bienvenido al Sistema de Control Logístico TIC - Gobernación de Aragua"
            mensaje = f"""Hola {nuevo_usuario.first_name} {nuevo_usuario.last_name},

Has sido registrado exitosamente en el Sistema Web de Control Logístico de Activos TIC.

Tus credenciales de acceso son las siguientes:
- Identificador de Acceso: {credencial_login}
- Contraseña: {raw_password}
- Rol Asignado: {nuevo_usuario.get_rol_display()}

Por motivos de seguridad, te recomendamos no compartir esta información.

Atentamente,
Dirección General de Tecnología y Sistematización de Procesos.
"""
            send_mail(
                subject=asunto,
                message=mensaje,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[nuevo_usuario.email],
                fail_silently=False
            )