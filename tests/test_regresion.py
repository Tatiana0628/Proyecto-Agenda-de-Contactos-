"""Pruebas de regresión: fijan el comportamiento que YA funcionaba en el primer parcial (CRUD).

Se ejecutan en cada pull request y en cada push a main. Si una funcionalidad nueva (búsqueda,
validación, duplicados) rompe algo que antes funcionaba, alguna de estas pruebas falla y el
workflow de CI se detiene antes de publicar la imagen en GHCR.
"""
from db import get_connection


def crear(client, nombre, telefono="", email="", notas=""):
    return client.post(
        "/add",
        data={"nombre": nombre, "telefono": telefono, "email": email, "notas": notas},
    )


def obtener_contactos():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT nombre, telefono, email, notas FROM contactos ORDER BY id;")
    filas = cur.fetchall()
    cur.close()
    conn.close()
    return filas


def test_regresion_formulario_de_nuevo_contacto_sigue_disponible(client):
    respuesta = client.get("/add")
    assert respuesta.status_code == 200
    assert "Nuevo contacto" in respuesta.get_data(as_text=True)


def test_regresion_crear_contacto_solo_con_nombre_sigue_funcionando(client):
    # En el primer parcial solo el nombre era obligatorio; la validación nueva no debe cambiarlo.
    respuesta = crear(client, "Ana Pérez")
    assert respuesta.status_code == 302
    assert obtener_contactos() == [("Ana Pérez", "", "", "")]


def test_regresion_crear_redirige_a_la_lista(client):
    respuesta = crear(client, "Ana Pérez")
    assert respuesta.headers["Location"].endswith("/")


def test_regresion_se_guardan_todos_los_campos(client):
    crear(client, "Ana Pérez", "3001234567", "ana@correo.com", "Compañera de trabajo")
    assert obtener_contactos() == [("Ana Pérez", "3001234567", "ana@correo.com", "Compañera de trabajo")]


def test_regresion_lista_sin_busqueda_muestra_todos_los_contactos(client):
    crear(client, "Ana Pérez")
    crear(client, "Carlos Gómez")
    crear(client, "Luisa Martínez")

    html = client.get("/").get_data(as_text=True)
    for nombre in ("Ana Pérez", "Carlos Gómez", "Luisa Martínez"):
        assert nombre in html


def test_regresion_lista_muestra_primero_el_contacto_mas_reciente(client):
    crear(client, "Primero")
    crear(client, "Segundo")

    html = client.get("/").get_data(as_text=True)
    assert html.index("Segundo") < html.index("Primero")


def test_regresion_formulario_de_edicion_carga_los_datos_actuales(client):
    crear(client, "Ana Pérez", "3001234567", "ana@correo.com", "Amiga")

    html = client.get("/edit/1").get_data(as_text=True)
    assert "Editar contacto" in html
    assert 'value="Ana Pérez"' in html
    assert 'value="ana@correo.com"' in html


def test_regresion_editar_solo_modifica_el_contacto_indicado(client):
    crear(client, "Ana Pérez")
    crear(client, "Carlos Gómez")

    client.post("/edit/1", data={"nombre": "Ana María", "telefono": "", "email": "", "notas": ""})
    assert obtener_contactos() == [("Ana María", "", "", ""), ("Carlos Gómez", "", "", "")]


def test_regresion_eliminar_solo_borra_el_contacto_indicado(client):
    crear(client, "Ana Pérez")
    crear(client, "Carlos Gómez")

    client.post("/delete/1")
    assert obtener_contactos() == [("Carlos Gómez", "", "", "")]


def test_regresion_eliminar_contacto_inexistente_no_genera_error(client):
    respuesta = client.post("/delete/999")
    assert respuesta.status_code == 302


def test_regresion_contacto_sin_disponibilidad_queda_disponible(client):
    # La columna disponibilidad (segundo parcial) no debe cambiar la forma de crear contactos del primero.
    crear(client, "Ana Pérez")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT disponibilidad FROM contactos;")
    assert cur.fetchone()[0] == "Disponible"
    cur.close()
    conn.close()


def test_regresion_buscar_sigue_respondiendo(client):
    crear(client, "Ana Pérez")
    respuesta = client.get("/buscar?nombre=ana")
    assert respuesta.status_code == 200
    assert "Ana Pérez" in respuesta.get_data(as_text=True)


def test_regresion_eliminar_solo_acepta_post(client):
    crear(client, "Ana Pérez")
    assert client.get("/delete/1").status_code == 405
    assert len(obtener_contactos()) == 1
