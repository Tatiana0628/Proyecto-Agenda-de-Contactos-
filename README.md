# Agenda de Contactos

## Integrantes

- Diego Alejandro Cano Muñoz
- Andrés Felipe Colonia Ocampo
- Kenneth Ibarra Velasco
- Lizeth Tatiana Moreno Rosero

Aplicación web para registrar y administrar contactos. Permite crear, consultar,
editar y eliminar registros, buscarlos por nombre y filtrar la lista por
disponibilidad. Los datos se guardan en PostgreSQL.

## Contenido

- [Funciones](#funciones)
- [Tecnologías](#tecnologías)
- [Estructura](#estructura-del-proyecto)
- [Arquitectura](#arquitectura)
- [Ejecución con Docker](#ejecución-con-docker)
- [Ejecución local](#ejecución-local-sin-docker)
- [Configuración](#configuración)
- [Uso y rutas](#uso-y-rutas)
- [API JSON](#api-json)
- [Validaciones](#validaciones)
- [Base de datos y persistencia](#base-de-datos-y-persistencia)
- [Pruebas](#pruebas)
- [Integración y entrega continua (CI/CD)](#integración-y-entrega-continua-cicd)
- [Seguridad (DevSecOps)](#seguridad-devsecops)
- [Observabilidad: logs](#observabilidad-logs)
- [Observabilidad: métricas, Prometheus y Grafana](#observabilidad-métricas-prometheus-y-grafana)
- [Flujo DevOps integrado](#flujo-devops-integrado)
- [Evidencias](#evidencias)

## Funciones

- Crear, editar y eliminar contactos.
- Mostrar los contactos ordenados del más reciente al más antiguo.
- Buscar por coincidencia parcial en el nombre, sin distinguir mayúsculas y
  minúsculas.
- Filtrar por `Disponible` o `No disponible`, y combinar el filtro con la
  búsqueda por nombre.
- Validar los datos al salir de los campos del formulario y nuevamente en el
  servidor al guardar.
- Rechazar teléfonos y correos duplicados. Para comparar, se normaliza el
  teléfono quitando todo excepto los dígitos y se compara el correo sin
  distinguir mayúsculas ni espacios exteriores.
- Consultar y validar contactos mediante endpoints JSON.

## Tecnologías

- Python 3.11
- Flask 3.0.3
- PostgreSQL 16 y `psycopg2`
- Docker y Docker Compose
- pytest para pruebas unitarias, de integración y de regresión
- GitHub Actions y GitHub Container Registry (GHCR)
- Gitleaks, Trivy y Dependabot (seguridad)
- `logging` de Python (logs), `prometheus-client`, Prometheus y Grafana (observabilidad)

## Estructura del proyecto

```text
.
├── app.py                       # Aplicación Flask, vistas y endpoints
├── db.py                        # Conexión, inicialización y consultas a PostgreSQL
├── validaciones.py              # Validación y normalización de datos
├── logs.py                      # Configuración de logs (consola y logs/app.log)
├── metricas.py                  # Métricas de Prometheus y endpoint /metrics
├── requirements.txt             # Dependencias de ejecución
├── requirements-dev.txt         # Dependencias de desarrollo y pruebas
├── pytest.ini                   # Configuración de pytest
├── Dockerfile                   # Imagen de la aplicación
├── docker-compose.yml           # Aplicación local y PostgreSQL
├── docker-compose.ghcr.yml      # Aplicación desde la imagen publicada en GHCR
├── docker-compose.monitoreo.yml # Imagen de GHCR + PostgreSQL + Prometheus + Grafana
├── monitoring/
│   ├── prometheus.yml           # Qué y cada cuánto lee Prometheus
│   └── grafana/                 # Fuente de datos y dashboard que Grafana carga solo
├── .gitleaks.toml               # Configuración de Gitleaks (secretos)
├── .trivyignore                 # Vulnerabilidades aceptadas (con su justificación)
├── .env.example                 # Ejemplo de variables de entorno
├── .github/workflows/ci-cd.yml  # Pruebas, seguridad y publicación de la imagen
├── .github/dependabot.yml       # Actualizaciones automáticas de dependencias
├── evidencias/                  # Capturas para la sustentación
├── tests/
│   ├── conftest.py              # Preparación de la base de pruebas y cliente Flask
│   ├── test_unitarias.py        # Pruebas de validación y normalización
│   ├── test_integracion.py      # Pruebas de rutas, persistencia y API
│   ├── test_regresion.py        # Pruebas de regresión del CRUD original
│   ├── test_logs.py             # Pruebas de los logs
│   └── test_metricas.py         # Pruebas de las métricas
├── templates/
│   ├── base.html                # Estructura común de las páginas
│   ├── index.html               # Listado, búsqueda y filtros
│   └── form.html                # Formulario de alta y edición
└── static/
    └── style.css                # Estilos de la interfaz
```

## Arquitectura

```mermaid
flowchart LR
    U[Navegador] -->|:8080| W["web<br/>Flask + logs + /metrics"]
    W -->|SQL| D[("db<br/>PostgreSQL 16")]
    W -->|logs/app.log| L[("volumen<br/>agenda_logs")]
    P["Prometheus<br/>:9090"] -->|lee /metrics cada 5 s| W
    G["Grafana<br/>:3000"] -->|consultas PromQL| P
    subgraph GitHub
        A[GitHub Actions] -->|publica| R[(GHCR)]
    end
    R -->|docker pull| W
```

- **web**: la aplicación Flask. Escribe logs en la consola y en `logs/app.log`, y expone sus métricas en
  `/metrics`.
- **db**: PostgreSQL con el volumen `agenda_data` para conservar los datos.
- **Prometheus** recolecta las métricas de `web` y **Grafana** las muestra en un dashboard.
- **GitHub Actions** prueba el código, revisa la seguridad y publica la imagen en **GHCR**; el despliegue con
  monitoreo (`docker-compose.monitoreo.yml`) usa esa imagen publicada.

## Ejecución con Docker

Requisitos: Docker Desktop (o Docker Engine) y Docker Compose v2.

1. Clona el repositorio y entra en su carpeta:

   ```bash
   git clone https://github.com/Tatiana0628/Proyecto-Agenda-de-Contactos-.git
   cd Proyecto-Agenda-de-Contactos-
   ```

2. Crea el archivo de configuración. Puedes conservar los valores de ejemplo
   para desarrollo local o modificarlos:

   ```bash
   cp .env.example .env
   ```

   En PowerShell, usa `Copy-Item .env.example .env`.

3. Construye la imagen y levanta la aplicación y PostgreSQL:

   ```bash
   docker compose up --build
   ```

4. Abre <http://localhost:8080>.

Para detener los contenedores sin borrar los datos:

```bash
docker compose down
```

Los datos están en el volumen `agenda_data`, que se conserva al ejecutar
`docker compose down`. Para borrar también la base de datos y todos sus datos:

```bash
docker compose down -v
```

> **Atención:** no uses `-v` si quieres conservar los contactos. Los valores
> predeterminados de `.env.example` son para desarrollo; configura credenciales
> seguras antes de exponer la aplicación fuera de un entorno local.

### Ejecutar la imagen publicada en GHCR

El archivo `docker-compose.ghcr.yml` usa
`ghcr.io/tatiana0628/agenda-contactos:latest` en lugar de construir la imagen
localmente. Si el paquete es accesible para tu cuenta:

```bash
docker compose -f docker-compose.ghcr.yml up -d
```

La aplicación queda disponible en <http://localhost:8080>. Esta configuración
usa el volumen independiente `agenda_data_ghcr`. Para detenerla:

```bash
docker compose -f docker-compose.ghcr.yml down
```

## Ejecución local sin Docker

Se necesita Python 3.11, PostgreSQL 16 y una base de datos accesible. Crea un
entorno virtual e instala las dependencias:

```bash
python -m venv .venv
```

Activa el entorno e instala el paquete:

```powershell
# Windows / PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

```bash
# Linux / macOS
source .venv/bin/activate
pip install -r requirements.txt
```

Configura las variables de conexión para que apunten a tu PostgreSQL local. Por
ejemplo, en PowerShell:

```powershell
$env:DB_HOST = "localhost"
$env:DB_PORT = "5432"
$env:DB_NAME = "agenda"
$env:DB_USER = "postgres"
$env:DB_PASSWORD = "postgres"
python app.py
```

En Linux o macOS:

```bash
DB_HOST=localhost DB_PORT=5432 DB_NAME=agenda DB_USER=postgres DB_PASSWORD=postgres python app.py
```

La aplicación crea la tabla al iniciar si no existe. En este modo se ejecuta
con el servidor de desarrollo de Flask; no está configurada como despliegue de
producción.

## Configuración

Docker Compose lee `.env` y pasa estas variables a la aplicación y a
PostgreSQL:

| Variable | Valor predeterminado | Descripción |
|---|---|---|
| `DB_HOST` | `db` en Compose | Host de PostgreSQL visto por la aplicación. En Compose es el nombre del servicio. |
| `DB_PORT` | `5432` | Puerto de PostgreSQL. |
| `DB_NAME` | `agenda` | Nombre de la base de datos. |
| `DB_USER` | `postgres` | Usuario de PostgreSQL. |
| `DB_PASSWORD` | `postgres` | Contraseña de PostgreSQL. |

`DB_HOST` y `DB_PORT` se fijan en `docker-compose.yml`; las otras tres
variables se pueden cambiar mediante `.env`. En ejecución directa con Python,
las variables de entorno del proceso se usan para la conexión. La aplicación
reintenta la conexión hasta diez veces, con una pausa de tres segundos entre
intentos.

## Uso y rutas

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Lista contactos; acepta filtros por query string. |
| `GET` | `/buscar` | Alias de la vista de listado y búsqueda. |
| `GET`, `POST` | `/add` | Muestra y procesa el formulario de creación. |
| `GET`, `POST` | `/edit/<id>` | Muestra y procesa la edición de un contacto. |
| `POST` | `/delete/<id>` | Elimina el contacto indicado. |

La búsqueda y el filtro se pueden combinar:

```text
/?nombre=ana&disponibilidad=Disponible
```

`nombre` busca coincidencias parciales; también se acepta `q` como alias.
`disponibilidad` acepta `Disponible` o `No disponible`. Los valores `todas` y
`todos` no aplican un filtro de disponibilidad.

## API JSON

Los endpoints de consulta devuelven un arreglo JSON con los campos
`id`, `nombre`, `telefono`, `email`, `notas` y `disponibilidad`.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/contactos` | Lista contactos en JSON. |
| `GET` | `/api/buscar` | Busca y filtra contactos en JSON. |
| `POST` | `/api/validar-contacto` | Valida datos sin guardarlos. |

Los endpoints `GET` aceptan los mismos parámetros `nombre`/`q` y
`disponibilidad`. La vista `/` también responde con JSON si se solicita con
`?format=json` o con el encabezado `Accept: application/json`.

El endpoint de validación recibe un objeto JSON con `nombre`, `telefono`,
`email` y `notas`; al editar, se puede incluir `id` para excluir el propio
contacto de la comprobación de duplicados:

```json
{
  "id": 1,
  "nombre": "Ana Pérez",
  "telefono": "+57 300 123 4567",
  "email": "ana@correo.com",
  "notas": "Amiga"
}
```

Su respuesta tiene esta forma:

```json
{
  "valido": true,
  "errores": []
}
```

Si hay datos incorrectos, `valido` será `false` y `errores` contendrá los
mensajes. El endpoint de validación responde `200`; los formularios de alta y
edición responden `400` ante errores de formato y `409` si el teléfono o email
ya está asociado a otro contacto. La edición de un identificador inexistente
responde `404`.

## Validaciones

- El nombre es obligatorio y admite hasta 100 caracteres.
- El teléfono es opcional; acepta dígitos, espacios, paréntesis, guiones y un
  signo `+` inicial. Debe contener entre 7 y 15 dígitos.
- El email es opcional, debe tener formato válido y no superar 100 caracteres.
- Las notas son opcionales y admiten hasta 255 caracteres.
- La disponibilidad se elige entre `Disponible` y `No disponible`; si no se
  envía, se usa `Disponible`.
- La interfaz consulta `/api/validar-contacto` al salir de los campos de texto.
  El servidor vuelve a validar los datos al guardar; la validación del
  navegador no sustituye la del servidor.

## Base de datos y persistencia

La tabla `contactos` se inicializa automáticamente y contiene:

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Identificador autoincremental. |
| `nombre` | `VARCHAR(100) NOT NULL` | Nombre del contacto. |
| `telefono` | `VARCHAR(30)` | Teléfono opcional. |
| `email` | `VARCHAR(100)` | Email opcional. |
| `notas` | `VARCHAR(255)` | Notas opcionales. |
| `disponibilidad` | `VARCHAR(50)` | Estado; por defecto `Disponible`. |

Al iniciar, `db.py` crea la tabla si no existe y añade la columna
`disponibilidad` a instalaciones anteriores que aún no la tengan. También
actualiza los valores nulos de esa columna a `Disponible`.

En Docker, el volumen nombrado conserva los datos aunque se eliminen los
contenedores. La configuración de GHCR usa un volumen diferente para separar
sus datos de los de la ejecución local.

## Pruebas

| Categoría | Archivo | Qué verifica |
|---|---|---|
| Unitarias | `tests/test_unitarias.py` | Validación y normalización de datos, sin base de datos. |
| Integración | `tests/test_integracion.py` | Flask + PostgreSQL: CRUD, búsqueda, filtros, validación, duplicados y API. |
| Regresión | `tests/test_regresion.py` | Que el CRUD del primer parcial siga funcionando igual después de cada cambio. |
| Logs | `tests/test_logs.py` | Que solicitudes, eventos y errores queden registrados con fecha, nivel y descripción. |
| Métricas | `tests/test_metricas.py` | Que `/metrics` refleje las solicitudes, los contactos y los rechazos reales. |

Las pruebas unitarias no necesitan base de datos. Las de integración requieren
PostgreSQL en `localhost:5432` con la base `agenda_test`, usuario `postgres` y
contraseña `postgres`. La configuración de pruebas fija estas credenciales y
vacía la tabla antes de cada prueba; **no apuntes las pruebas a una base con
datos que quieras conservar**.

Una forma de crear la base de pruebas localmente con Docker es:

```bash
docker run --name agenda-db-test -e POSTGRES_DB=agenda_test -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres -p 5432:5432 -d postgres:16
```

Instala las dependencias de desarrollo y ejecuta la suite:

```bash
pip install -r requirements-dev.txt
pytest -v
```

Al terminar, detén y elimina el contenedor de pruebas:

```bash
docker stop agenda-db-test
docker rm agenda-db-test
```

## Integración y entrega continua (CI/CD)

El workflow [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) se ejecuta en cada Pull Request
hacia `main` y en cada push a `main`:

```text
Pruebas (pytest) ─────────────────┐
Seguridad - secretos (Gitleaks) ──┼──► Construir y publicar en GHCR ──► Seguridad - imagen (Trivy)
Seguridad - dependencias (Trivy) ─┘        (solo push a main)
```

1. **Pruebas**: configura Python 3.11 y PostgreSQL 16, instala `requirements-dev.txt` y ejecuta `pytest -v`.
2. **Seguridad - secretos** y **Seguridad - dependencias** corren en paralelo con las pruebas (ver
   [Seguridad](#seguridad-devsecops)).
3. Solo si los tres jobs pasan, un push a `main` activa **Construir y publicar**, que publica
   `ghcr.io/tatiana0628/agenda-contactos` con las etiquetas `latest` y `sha-<commit>`.
4. **Seguridad - imagen** escanea la imagen recién publicada (por su digest).

Los Pull Requests ejecutan pruebas y seguridad, pero no publican la imagen. Si cualquier job falla, el
workflow queda en rojo y se ve en la pestaña **Actions** qué paso falló.

## Seguridad (DevSecOps)

| Riesgo | Herramienta | Dónde | Cuándo falla el pipeline |
|---|---|---|---|
| Secretos o credenciales en el código o en el historial | **Gitleaks** (`.gitleaks.toml`) | Job `secretos` | Si encuentra cualquier secreto |
| Vulnerabilidades en dependencias (`requirements*.txt`) y malas prácticas en el `Dockerfile` | **Trivy** `fs` | Job `dependencias` | Vulnerabilidad ALTA o CRÍTICA con parche disponible |
| Vulnerabilidades en la imagen Docker publicada | **Trivy** `image` | Job `escaneo-imagen` | Vulnerabilidad CRÍTICA con parche disponible |
| Dependencias desactualizadas | **Dependabot** (`.github/dependabot.yml`) | Pull Requests automáticos | — |

- Los reportes completos de Trivy se publican en la pestaña **Security → Code scanning** del repositorio.
- La imagen corre con un **usuario sin privilegios** (`appuser`), no como root.
- El modo debug de Flask (depurador interactivo) está **desactivado** por defecto; solo se activa con
  `FLASK_DEBUG=1` en desarrollo.
- Para aceptar temporalmente una vulnerabilidad sin parche, se agrega su CVE a `.trivyignore` con el motivo.

Para comprobar Gitleaks, se puede subir en una rama de prueba un archivo con un token falso (por ejemplo
`token = "ghp_` seguido de 36 letras y números): el job `secretos` falla y muestra el archivo y la línea.

## Observabilidad: logs

La aplicación usa el módulo `logging` de Python ([`logs.py`](logs.py)). Cada línea tiene **fecha y hora,
nivel, origen y descripción**:

```text
2026-12-01 10:15:02 | INFO     | agenda | Aplicación iniciada en el puerto 5000 (debug=False)
2026-12-01 10:15:20 | INFO     | agenda | Contacto creado: id=3 nombre=Ana Pérez
2026-12-01 10:15:20 | INFO     | agenda | Solicitud POST /add -> 302 (8.4 ms) desde 172.18.0.1
2026-12-01 10:15:41 | WARNING  | agenda | Contacto rechazado al crear (409): El teléfono ya está registrado...
2026-12-01 10:16:03 | ERROR    | agenda | Error no controlado en GET /: ... (con la traza completa)
```

Se registran: inicio y cierre de la app, cada solicitud (método, ruta, código y duración), contactos creados,
editados y eliminados, datos rechazados por la validación, problemas de conexión con PostgreSQL y errores no
controlados con su traza. Las solicitudes con código 4xx se registran como `WARNING` y las 5xx como `ERROR`.

| Variable | Valor por defecto | Uso |
|---|---|---|
| `LOG_LEVEL` | `INFO` | Nivel mínimo: `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `LOG_FILE` | `logs/app.log` | Archivo de logs (rota a 1 MB, guarda 3 copias). Vacío = solo consola |

Consultar los logs:

```bash
docker compose logs -f web                                  # en vivo
docker compose logs web | grep -E "WARNING|ERROR"           # solo advertencias y errores (PowerShell: findstr "WARNING ERROR")
docker compose exec web tail -n 50 logs/app.log             # el archivo dentro del contenedor
```

(Con el despliegue de monitoreo, agregar `-f docker-compose.monitoreo.yml` después de `docker compose`.)

## Observabilidad: métricas, Prometheus y Grafana

La aplicación expone sus métricas en **`/metrics`** ([`metricas.py`](metricas.py)):

| Métrica | Tipo | Qué mide |
|---|---|---|
| `agenda_http_requests_total{metodo,ruta,codigo}` | Counter | Solicitudes recibidas |
| `agenda_http_request_duration_seconds{metodo,ruta}` | Histogram | Tiempo de respuesta |
| `agenda_contactos_creados_total`, `_editados_total`, `_eliminados_total` | Counter | Operaciones sobre contactos |
| `agenda_validaciones_rechazadas_total{motivo,origen}` | Counter | Datos rechazados: `formato` (400) o `duplicado` (409) |
| `agenda_contactos_total` | Gauge | Contactos guardados en la base de datos |

Levantar la aplicación (imagen publicada en GHCR) con PostgreSQL, Prometheus y Grafana:

```bash
docker compose -f docker-compose.monitoreo.yml up -d
```

| Servicio | URL |
|---|---|
| Aplicación | <http://localhost:8080> |
| Métricas | <http://localhost:8080/metrics> |
| Prometheus | <http://localhost:9090> (Status → Targets: `agenda` debe estar **UP**) |
| Grafana | <http://localhost:3000> (usuario `admin`, contraseña `admin`) |

En Grafana, el dashboard **Agenda de Contactos - Observabilidad** se carga solo (carpeta *Agenda de
Contactos*) y se actualiza cada 5 segundos: aplicación activa, contactos guardados, solicitudes por segundo,
porcentaje de errores, solicitudes por ruta y por código, tiempo de respuesta p50/p95, contactos creados,
editados y eliminados, y validaciones rechazadas por motivo.

Para comprobar que las métricas son reales: crear un contacto, intentar crear otro con el mismo teléfono y ver
en Grafana cómo suben *Contactos guardados* y *Validaciones rechazadas (duplicado)*.

Para probar una imagen construida localmente en lugar de la de GHCR:

```bash
docker build -t agenda-local .
WEB_IMAGE=agenda-local docker compose -f docker-compose.monitoreo.yml up -d     # PowerShell: $env:WEB_IMAGE="agenda-local"
```

Para detener: `docker compose -f docker-compose.monitoreo.yml down` (con `-v` se borran también los datos).

## Flujo DevOps integrado

1. Un integrante crea una rama, hace cambios y abre un Pull Request hacia `main`.
2. **GitHub Actions** ejecuta en paralelo las pruebas, Gitleaks y Trivy sobre el código. Si algo falla, el PR
   queda en rojo y no se debe hacer merge.
3. Tras el merge a `main`, se repiten las verificaciones y, si pasan, se **construye y publica** la imagen en
   GHCR con las etiquetas `latest` y `sha-<commit>`.
4. **Trivy** escanea la imagen publicada y deja el reporte en la pestaña Security.
5. La aplicación se **despliega con la imagen publicada** usando `docker-compose.monitoreo.yml`.
6. **Prometheus** recolecta las métricas de `/metrics` y **Grafana** las muestra en el dashboard.
7. La aplicación **genera logs** de cada solicitud, evento y error, que se consultan con `docker compose logs`
   o en `logs/app.log`.

Automatizado: pruebas, análisis de seguridad, construcción y publicación de la imagen, recolección de
métricas. Manual: revisión y merge de los PR, despliegue con `docker compose` y revisión de los dashboards.

## Evidencias

Las capturas de funcionamiento están en la carpeta [`evidencias/`](evidencias/): pruebas, workflows de CI/CD,
imagen publicada en GHCR, análisis de seguridad, logs y dashboard de Grafana.

## Equipo

- Diego Alejandro Cano Muñoz
- Andres Felipe Colonia Ocampo
- Kenneth Ibarra Velasco
- Lizeth Tatiana Moreno Rosero
