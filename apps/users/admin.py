from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'first_name', 'last_name', 'rol', 'area', 'is_active']
    
    # Este panel es para cuando EDITAS un usuario que ya existe
    fieldsets = UserAdmin.fieldsets + (
        ('Información Institucional', {'fields': ('cedula', 'rol', 'area')}),
    )
    
    # ESTA ES LA CLAVE: Este panel es para cuando CREAS un usuario nuevo
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Información Institucional', {
            'classes': ('wide',),
            'fields': ('cedula', 'rol', 'area', 'first_name', 'last_name', 'email')}
        ),
    )

admin.site.register(CustomUser, CustomUserAdmin)