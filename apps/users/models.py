from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import AbstractUser

class CustomUser(AbstractUser):
    # Definición estricta de Roles (RBAC) según especificaciones
    ROLE_CHOICES = (
        ('SUPERADMIN', 'Super Administrador (Jefe de Dpto)'),
        ('SUPERUSER', 'Super Usuario (Dev)'),
        ('LIDER', 'Líder de Área'),
        ('EMPLEADO', 'Empleado Operativo'),
    )

    cedula = models.CharField(max_length=15, unique=True, verbose_name="Cédula de Identidad")
    rol = models.CharField(max_length=20, choices=ROLE_CHOICES, default='EMPLEADO')
    
    # Lazy reference a inventario.Area
    area = models.ForeignKey(
        'inventario.Area', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='usuarios'
    )

    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self):
        return f"{self.username} ({self.first_name} {self.last_name}) - {self.get_rol_display()}"