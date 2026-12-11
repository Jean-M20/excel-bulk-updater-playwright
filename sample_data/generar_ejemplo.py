"""Genera sample_data/cambios.xlsx con cambios ficticios (incluye errores a propósito)."""
from pathlib import Path

import pandas as pd

filas = [
    ("EST-1001", "Retirado", "Solicitud de retiro voluntario"),
    ("EST-1002", "Aplazado", "Aplaza semestre por viaje"),
    ("est-1003 ", "graduado", "Formato irregular: el bot lo normaliza"),
    ("EST-1004", "Activo", "Ya está activo: no se modifica"),
    ("EST-1005", "Suspendido", "Condición no válida: se omite"),
    ("EST-9999", "Inactivo", "Código inexistente: error controlado"),
    ("EST-1006", "Inactivo", "Sin matrícula en el periodo"),
    ("EST-1001", "Activo", "Duplicado en el archivo: se omite"),
    ("", "Retirado", "Código vacío: se omite"),
    ("EST-1007", "Graduado", "Cumplió requisitos de grado"),
]
df = pd.DataFrame(filas, columns=["codigo", "nueva_condicion", "observacion"])
ruta = Path(__file__).with_name("cambios.xlsx")
df.to_excel(ruta, index=False)
print(f"Archivo creado: {ruta} ({len(df)} filas)")
