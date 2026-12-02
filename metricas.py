"""Observabilidad - métricas de la aplicación para Prometheus.

Expone GET /metrics en el formato de texto de Prometheus. Prometheus lee este endpoint cada pocos
segundos y Grafana dibuja las métricas en el dashboard.

Métricas:
  agenda_http_requests_total{metodo, ruta, codigo}      solicitudes recibidas
  agenda_http_request_duration_seconds{metodo, ruta}    tiempo de respuesta (histograma)
  agenda_contactos_creados_total / _editados_ / _eliminados_total
  agenda_validaciones_rechazadas_total{motivo, origen}  datos rechazados: formato (400) o duplicado (409)
  agenda_contactos_total                                contactos guardados ahora en la base de datos
"""
import time

from flask import Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

SOLICITUDES = Counter(
    "agenda_http_requests_total", "Solicitudes HTTP recibidas", ["metodo", "ruta", "codigo"]
)
DURACION = Histogram(
    "agenda_http_request_duration_seconds", "Tiempo de respuesta de las solicitudes HTTP", ["metodo", "ruta"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
CONTACTOS_CREADOS = Counter("agenda_contactos_creados_total", "Contactos creados")
CONTACTOS_EDITADOS = Counter("agenda_contactos_editados_total", "Contactos editados")
CONTACTOS_ELIMINADOS = Counter("agenda_contactos_eliminados_total", "Contactos eliminados")
VALIDACIONES_RECHAZADAS = Counter(
    "agenda_validaciones_rechazadas_total",
    "Datos de contacto rechazados por la validación",
    ["motivo", "origen"],  # motivo: formato | duplicado    origen: formulario | api
)
CONTACTOS_TOTAL = Gauge("agenda_contactos_total", "Contactos guardados en la base de datos")


def registrar_rechazo(codigo, origen):
    """Cuenta un rechazo de la validación: 400 = formato, 409 = duplicado."""
    motivo = "duplicado" if codigo == 409 else "formato"
    VALIDACIONES_RECHAZADAS.labels(motivo=motivo, origen=origen).inc()


def registrar_metricas(app, contar_contactos):
    """Mide cada solicitud y publica GET /metrics.

    contar_contactos: función que devuelve cuántos contactos hay; se llama cada vez que Prometheus lee /metrics.
    """
    def _total():
        try:
            return contar_contactos()
        except Exception:  # si la base de datos no responde, la métrica queda vacía en vez de romper /metrics
            return float("nan")

    CONTACTOS_TOTAL.set_function(_total)

    @app.before_request
    def _inicio():
        g.inicio_metricas = time.perf_counter()

    @app.after_request
    def _medir(respuesta):
        if request.path != "/metrics" and not request.path.startswith("/static/"):
            # Se usa la plantilla de la ruta (/edit/<int:contacto_id>) y no la URL real (/edit/7)
            # para no crear una serie distinta por cada contacto.
            ruta = request.url_rule.rule if request.url_rule else "no_encontrada"
            duracion = time.perf_counter() - g.get("inicio_metricas", time.perf_counter())
            SOLICITUDES.labels(metodo=request.method, ruta=ruta, codigo=respuesta.status_code).inc()
            DURACION.labels(metodo=request.method, ruta=ruta).observe(duracion)
        return respuesta

    @app.route("/metrics")
    def metrics():
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
