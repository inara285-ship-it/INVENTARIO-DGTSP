from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()

class CedulaOrUsernameBackend(ModelBackend):
    """
    Motor de autenticación personalizado.
    - SUPERADMIN / SUPERUSER -> Entran obligatoriamente con 'username'
    - LIDER / EMPLEADO -> Entran obligatoriamente con 'cedula' (Ej: V-12345678)
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            # Buscamos al usuario ya sea por username o por cédula
            user = User.objects.get(Q(username=username) | Q(cedula=username))
        except User.DoesNotExist:
            return None

        # APLICAMOS LA REGLA ESTRICTA DEL NEGOCIO
        if user.rol in ['SUPERADMIN', 'SUPERUSER'] and user.username != username:
            # Si un admin intenta entrar con su cédula, lo rechazamos
            return None 
            
        if user.rol in ['LIDER', 'EMPLEADO'] and user.cedula != username:
            # Si un empleado intenta entrar con su username, lo rechazamos
            return None

        # Si pasa las reglas y la contraseña es correcta, le damos acceso
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
            
        return None