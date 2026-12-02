# Evidencias de funcionamiento

Guardar aquí las capturas (PNG) con estos nombres. Cada una debe mostrar fecha/hora o el commit para que se
vea que es una ejecución real.

| Archivo | Qué debe verse | Responsable |
|---|---|---|
| `01-pruebas-local.png` | `pytest -v` en la terminal con todas las pruebas en verde | Integrante 1 |
| `02-logs-consola.png` | `docker compose logs web` con solicitudes, un contacto creado y un WARNING de validación | Integrante 1 |
| `03-logs-error.png` | Un `ERROR` con su traza (por ejemplo, deteniendo la base de datos y entrando a la app) | Integrante 1 |
| `04-metrics-endpoint.png` | <http://localhost:8080/metrics> mostrando las métricas `agenda_*` | Integrante 2 |
| `05-metrica-duplicado.png` | `agenda_validaciones_rechazadas_total{motivo="duplicado"}` aumentando tras un duplicado | Integrante 2 |
| `06-actions-pipeline.png` | Pestaña Actions con el workflow completo en verde (5 jobs) | Integrante 3 |
| `07-gitleaks-detecta.png` | Job `secretos` en rojo al subir un token falso en una rama de prueba | Integrante 3 |
| `08-security-tab.png` | Pestaña Security → Code scanning con los reportes de Trivy | Integrante 3 |
| `09-ghcr-imagen.png` | Packages → `agenda-contactos` con las etiquetas `latest` y `sha-...` | Integrante 4 |
| `10-prometheus-targets.png` | Prometheus → Status → Targets con `agenda` en estado UP | Integrante 4 |
| `11-grafana-dashboard.png` | Dashboard "Agenda de Contactos - Observabilidad" con datos | Integrante 4 |
