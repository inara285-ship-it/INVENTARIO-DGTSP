# Usamos una imagen oficial y ligera de Python
FROM python:3.11-slim

# Variables de entorno para que Python no genere archivos .pyc y no use buffer
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Directorio de trabajo dentro del contenedor
WORKDIR /app

# Instalamos dependencias del sistema necesarias para compilar ciertas librerías (como psycopg2)
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev libpango-1.0-0 libpangoft2-1.0-0 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copiamos e instalamos los requerimientos
COPY requirements.txt /app/
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Copiamos el resto del proyecto
COPY . /app/