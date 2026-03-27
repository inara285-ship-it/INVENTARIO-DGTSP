from rest_framework import serializers
from .models import CustomUser

class UserSerializer(serializers.ModelSerializer):
    # Campo de solo lectura para ver el nombre del área sin hacer más peticiones
    area_nombre = serializers.CharField(source='area.nombre', read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'password', 'first_name', 'last_name', 
            'email', 'cedula', 'rol', 'area', 'area_nombre', 'is_active'
        ]
        # Hacemos que la contraseña sea de "solo escritura" (write_only). 
        # Así, cuando enviemos los datos al frontend, el hash de la contraseña jamás viajará.
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def create(self, validated_data):
        """
        Sobrescribimos la creación para encriptar la contraseña correctamente.
        """
        # Extraemos la contraseña del diccionario de datos
        password = validated_data.pop('password', None)
        
        # Creamos la instancia del usuario sin guardar aún
        instance = self.Meta.model(**validated_data)
        
        if password is not None:
            # set_password aplica el hash (PBKDF2 por defecto en Django)
            instance.set_password(password)
            
        instance.save()
        return instance