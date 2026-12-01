"""Observabilidad - registro de eventos (logs) de la aplicación.

Cada línea incluye fecha y hora, nivel de severidad, origen y descripción del evento:
    2026-12-01 10:15:02 | INFO     | agenda | Solicitud GET / -> 200 (12.3 ms) desde 172.18.0.1

Los logs se escriben en la consola (docker compose logs web) y en un archivo
(LOG_FILE, por defecto logs/app.log) que rota al llegar a 1 MB.
"""
import logging
import os
import signal
import sys
import time
from logging.handlers import RotatingFileHandler

from flask import g, request
from werkzeug.exceptions import HTTPException

FORMATO = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"

logger = logging.getLogger("agenda")

# Rutas que se consultan con mucha frecuencia y no aportan información (llenarían el log)
RUTAS_SIN_LOG = ("/static/", "/metrics")


def _configurar_handlers():
    if logger.handlers:  # ya configurado (por ejemplo, al importar la app varias veces en las pruebas)
        return
    logger.setLevel(os.environ.get("LOG_LEVEL", "INFO").upper())
    formato = logging.Formatter(FORMATO, FORMATO_FECHA)

    consola = logging.StreamHandler(sys.stdout)
    consola.setFormatter(formato)
    logger.addHandler(consola)

    archivo = os.environ.get("LOG_FILE", os.path.join("logs", "app.log"))
    if archivo:
        try:
            os.makedirs(os.path.dirname(archivo) or ".", exist_ok=True)
            manejador = RotatingFileHandler(archivo, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
            manejador.setFormatter(formato)
            logger.addHandler(manejador)
        except OSError as error:
            logger.warning("No se pudo abrir el archivo de logs %s (%s); solo se usará la consola", archivo, error)

    logger.propagate = False


def configurar_logs(app):
    """Registra en la app los logs de solicitudes, errores y cierre."""
    _configurar_handlers()

    @app.before_request
    def _inicio_solicitud():
        g.inicio_solicitud = time.perf_counter()

    @app.after_request
    def _registrar_solicitud(respuesta):
        if not request.path.startswith(RUTAS_SIN_LOG):
            duracion_ms = (time.perf_counter() - g.get("inicio_solicitud", time.perf_counter())) * 1000
            if respuesta.status_code >= 500:
                nivel = logging.ERROR
            elif respuesta.status_code >= 400:
                nivel = logging.WARNING
            else:
                nivel = logging.INFO
            logger.log(
                nivel,
                "Solicitud %s %s -> %s (%.1f ms) desde %s",
                request.method, request.full_path.rstrip("?"), respuesta.status_code, duracion_ms,
                request.remote_addr,
            )
        return respuesta

    @app.errorhandler(Exception)
    def _registrar_error(error):
        if isinstance(error, HTTPException):  # 404, 405...: los registra after_request
            return error
        logger.exception("Error no controlado en %s %s: %s", request.method, request.path, error)
        return "Ocurrió un error interno. Revisa los logs de la aplicación.", 500

    return logger


def registrar_cierre():
    """Convierte la señal de "docker stop" (SIGTERM) en una salida normal, para poder registrar el cierre."""
    def _terminar(signum, frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, _terminar)
