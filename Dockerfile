FROM python:3.15-slim

# No generar archivos .pyc y mostrar los logs de inmediato (sin búfer)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# DevSecOps: la aplicación no corre como root. Se crea un usuario sin privilegios
# dueño de la carpeta de logs (donde la app escribe logs/app.log).
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/logs \
    && chown -R appuser:appuser /app/logs
USER appuser

EXPOSE 5000

CMD ["python", "app.py"]
