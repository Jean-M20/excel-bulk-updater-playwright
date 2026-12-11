# 🤖 Excel → Web Bulk Updater (Python + Playwright)

Bot que **actualiza registros masivamente en una plataforma web que no tiene API**, a partir de un archivo Excel, y genera un **reporte de resultado por cada fila**.

> Versión genérica y de portafolio de una automatización que diseñé para un proceso académico real. Todo el código, la plataforma de demostración y los datos de este repositorio son **ficticios**.

![Demo del bot](docs/demo.gif)

## El problema

Actualizar la condición académica de cientos de estudiantes (activo, retirado, aplazado, graduado…) significaba entrar a la plataforma, buscar cada registro, cambiar el dato y guardar, **uno por uno**. Era lento, propenso a errores y sin trazabilidad.

## La solución

```mermaid
flowchart LR
    A[📄 Excel con cambios] --> B[Validación<br/>columnas · formatos · duplicados]
    B -->|filas válidas| C[🤖 Bot Playwright<br/>login · búsqueda · edición]
    B -->|filas inválidas| E
    C --> D[(Plataforma web<br/>sin API)]
    C --> E[📊 Reporte Excel<br/>detalle + resumen]
```

- **Validación previa**: normaliza códigos y condiciones, detecta columnas faltantes, valores no válidos, vacíos y duplicados. Lo inválido no se envía.
- **Idempotente**: si el registro ya tiene la condición pedida, lo marca `SIN CAMBIO` y no lo toca.
- **Robusto**: reintentos ante timeouts y errores controlados (registro inexistente, respuesta de error de la plataforma).
- **Modo `--dry-run`**: recorre y valida todo sin modificar nada.
- **Reporte Excel** con hoja `detalle` (estado por fila, condición anterior, tiempo) y hoja `resumen`.
- **Credenciales por variables de entorno**, nunca en el código.

## Pruébalo en 3 minutos

```bash
pip install -r requirements.txt
python -m playwright install chromium

python demo_app/app.py                      # 1) levanta la plataforma demo en http://127.0.0.1:5000
python sample_data/generar_ejemplo.py       # 2) crea sample_data/cambios.xlsx (incluye errores a propósito)
python bot/updater.py --excel sample_data/cambios.xlsx --headed --slow-mo 300   # 3) ejecuta el bot
```

Resultado con el archivo de ejemplo (10 filas):

| Estado | Cantidad | Qué significa |
|---|---|---|
| OK | 5 | Actualizado en la plataforma |
| OMITIDO | 3 | Rechazado en la validación (vacío, duplicado, condición no válida) |
| SIN CAMBIO | 1 | Ya tenía la condición solicitada |
| ERROR | 1 | El código no existe en la plataforma |

## Estructura

```
├── bot/updater.py          # el bot (validación, navegación, reporte)
├── demo_app/               # plataforma académica de demostración (Flask + SQLite, sin API)
├── sample_data/            # generador del Excel de ejemplo
├── docs/grabar_demo.py     # genera el GIF de la demo
└── tests/                  # pruebas de la validación
```

## Lecciones aprendidas

- **Estandarizar la entrada vale más que optimizar el bot**: la mayoría de los fallos venían de datos mal formateados.
- **El reporte genera confianza**: el equipo adoptó la herramienta cuando pudo ver qué pasó con cada registro.
- **No todo necesita una API**: cuando el sistema no la ofrece, la automatización del navegador es una salida válida, siempre que se haga con validación, trazabilidad y permisos del dueño del sistema.

---

**English summary** — A Python + Playwright bot that bulk-updates records in a web platform with no API, driven by an Excel file. It validates input (missing columns, invalid values, duplicates), skips unchanged records, retries on timeouts, supports dry runs and writes a per-row Excel report. Includes a fictitious Flask demo platform so anyone can run it end to end.

**Stack:** Python · Playwright · pandas · openpyxl · Flask (demo)
**Autor:** [Jean Manotas](https://www.linkedin.com/in/jean-manotas) · Licencia MIT
