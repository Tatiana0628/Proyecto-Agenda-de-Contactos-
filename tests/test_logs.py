"""Pruebas de los logs: verifican que los eventos relevantes quedan registrados con su nivel."""
import logging

import pytest

from logs import FORMATO, FORMATO_FECHA


@pytest.fixture
def registros(caplog):
    """Captura lo que se escribe en el logger "agenda" (que no propaga al logger raíz)."""
    logger = logging.getLogger("agenda")
    logger.addHandler(caplog.handler)
    caplog.set_level(logging.INFO, logger="agenda")
    yield caplog
    logger.removeHandler(caplog.handler)


def mensajes(caplog, nivel=None):
    return [r.getMessage() for r in caplog.records if nivel is None or r.levelno == nivel]


def test_formato_incluye_fecha_nivel_y_descripcion():
    linea = logging.Formatter(FORMATO, FORMATO_FECHA).format(
        logging.LogRecord("agenda", logging.ERROR, __file__, 1, "Algo falló", None, None)
    )
    fecha, nivel, origen, descripcion = [parte.strip() for parte in linea.split("|")]
    assert len(fecha) == 19 and fecha[4] == "-" and fecha[13] == ":"
    assert nivel == "ERROR"
    assert origen == "agenda"
    assert descripcion == "Algo falló"


def test_cada_solicitud_queda_registrada(client, registros):
    client.get("/")
    assert any(m.startswith("Solicitud GET / -> 200") for m in mensajes(registros, logging.INFO))


def test_solicitud_a_ruta_inexistente_se_registra_como_warning(client, registros):
    client.get("/no-existe")
    assert any("Solicitud GET /no-existe -> 404" in m for m in mensajes(registros, logging.WARNING))


def test_crear_contacto_registra_el_evento(client, registros):
    client.post("/add", data={"nombre": "Ana Pérez", "telefono": "3001234567"})
    assert "Contacto creado: id=1 nombre=Ana Pérez" in mensajes(registros, logging.INFO)


def test_contacto_rechazado_se_registra_como_warning(client, registros):
    client.post("/add", data={"nombre": "Ana", "email": "correo-malo"})
    assert any(m.startswith("Contacto rechazado al crear (400)") for m in mensajes(registros, logging.WARNING))


def test_eliminar_contacto_inexistente_se_registra_como_warning(client, registros):
    client.post("/delete/999")
    assert "Se intentó eliminar el contacto id=999, que no existe" in mensajes(registros, logging.WARNING)


def test_error_no_controlado_se_registra_con_nivel_error(client, registros, monkeypatch):
    import app as modulo_app

    def falla(*args, **kwargs):
        raise RuntimeError("base de datos caída")

    monkeypatch.setattr(modulo_app, "get_connection", falla)
    respuesta = client.get("/")

    assert respuesta.status_code == 500
    errores = [r for r in registros.records if r.levelno == logging.ERROR]
    assert any("Error no controlado en GET /" in r.getMessage() for r in errores)
    assert any(r.exc_info for r in errores)  # incluye la traza de la excepción
