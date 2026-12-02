"""Pruebas de las métricas: verifican que /metrics refleja lo que realmente pasa en la aplicación."""
from prometheus_client import REGISTRY


def valor(nombre, **etiquetas):
    """Valor actual de una métrica (0 si todavía no tiene datos)."""
    return REGISTRY.get_sample_value(nombre, etiquetas) or 0.0


def test_endpoint_metrics_responde_en_formato_prometheus(client):
    respuesta = client.get("/metrics")
    assert respuesta.status_code == 200
    assert respuesta.mimetype == "text/plain"
    texto = respuesta.get_data(as_text=True)
    assert "# TYPE agenda_http_requests_total counter" in texto
    assert "agenda_contactos_total" in texto


def test_cada_solicitud_aumenta_el_contador_con_su_ruta_y_codigo(client):
    antes = valor("agenda_http_requests_total", metodo="GET", ruta="/", codigo="200")
    client.get("/")
    client.get("/")
    assert valor("agenda_http_requests_total", metodo="GET", ruta="/", codigo="200") == antes + 2


def test_la_ruta_usa_la_plantilla_y_no_el_id(client):
    client.get("/edit/999")
    assert valor("agenda_http_requests_total", metodo="GET", ruta="/edit/<int:contacto_id>", codigo="404") >= 1


def test_duracion_de_las_solicitudes_queda_registrada(client):
    antes = valor("agenda_http_request_duration_seconds_count", metodo="GET", ruta="/")
    client.get("/")
    assert valor("agenda_http_request_duration_seconds_count", metodo="GET", ruta="/") == antes + 1


def test_crear_y_eliminar_contacto_actualiza_contadores_y_total(client):
    creados = valor("agenda_contactos_creados_total")
    eliminados = valor("agenda_contactos_eliminados_total")

    client.post("/add", data={"nombre": "Ana Pérez"})
    client.post("/add", data={"nombre": "Carlos Gómez"})
    assert valor("agenda_contactos_creados_total") == creados + 2
    assert valor("agenda_contactos_total") == 2  # se consulta en la base de datos

    client.post("/delete/1")
    assert valor("agenda_contactos_eliminados_total") == eliminados + 1
    assert valor("agenda_contactos_total") == 1


def test_rechazo_por_formato_y_por_duplicado_se_cuentan_por_separado(client):
    formato = valor("agenda_validaciones_rechazadas_total", motivo="formato", origen="formulario")
    duplicado = valor("agenda_validaciones_rechazadas_total", motivo="duplicado", origen="formulario")

    client.post("/add", data={"nombre": "Ana", "email": "correo-malo"})          # 400
    client.post("/add", data={"nombre": "Ana", "telefono": "3001234567"})
    client.post("/add", data={"nombre": "Otra", "telefono": "300 123 4567"})     # 409

    assert valor("agenda_validaciones_rechazadas_total", motivo="formato", origen="formulario") == formato + 1
    assert valor("agenda_validaciones_rechazadas_total", motivo="duplicado", origen="formulario") == duplicado + 1


def test_rechazo_desde_el_endpoint_de_validacion_tiene_origen_api(client):
    antes = valor("agenda_validaciones_rechazadas_total", motivo="formato", origen="api")
    client.post("/api/validar-contacto", json={"nombre": ""})
    assert valor("agenda_validaciones_rechazadas_total", motivo="formato", origen="api") == antes + 1


def test_las_lecturas_de_metrics_no_se_cuentan_como_solicitudes(client):
    antes = valor("agenda_http_requests_total", metodo="GET", ruta="/metrics", codigo="200")
    client.get("/metrics")
    assert valor("agenda_http_requests_total", metodo="GET", ruta="/metrics", codigo="200") == antes == 0
