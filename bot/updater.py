"""
Bot de actualización masiva: Excel -> plataforma web (sin API) -> reporte.

Lee un archivo Excel con columnas  codigo | nueva_condicion | observacion,
inicia sesión en la plataforma, busca cada registro, aplica el cambio y
genera un reporte con el resultado de cada fila (OK / ERROR + detalle).

Uso:
    python bot/updater.py --excel sample_data/cambios.xlsx
    python bot/updater.py --excel sample_data/cambios.xlsx --headed --slow-mo 300
    python bot/updater.py --excel ... --dry-run      # valida sin modificar nada

Variables de entorno (opcionales):
    APP_URL      URL base de la plataforma  (por defecto http://127.0.0.1:5000)
    APP_USER     usuario                    (por defecto demo)
    APP_PASSWORD clave                      (por defecto demo123)
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd
from playwright.sync_api import Page, TimeoutError as PWTimeout, sync_playwright

COLUMNAS = ["codigo", "nueva_condicion", "observacion"]
CONDICIONES_VALIDAS = {"Activo", "Inactivo", "Retirado", "Graduado", "Aplazado"}

log = logging.getLogger("updater")


@dataclass
class Resultado:
    fila: int
    codigo: str
    nueva_condicion: str
    estado: str = "PENDIENTE"
    detalle: str = ""
    condicion_anterior: str = ""
    segundos: float = 0.0
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------- validación
def cargar_y_validar(ruta: Path) -> tuple[pd.DataFrame, list[Resultado]]:
    """Lee el Excel, normaliza columnas y separa filas inválidas (no se envían)."""
    df = pd.read_excel(ruta, dtype=str).fillna("")
    df.columns = [c.strip().lower() for c in df.columns]
    faltantes = [c for c in COLUMNAS if c not in df.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas en el Excel: {faltantes}")

    df["codigo"] = df["codigo"].str.strip().str.upper()
    df["nueva_condicion"] = df["nueva_condicion"].str.strip().str.capitalize()
    df["fila"] = range(2, len(df) + 2)  # fila real en Excel (1 = encabezado)

    invalidos: list[Resultado] = []
    vistos: set[str] = set()
    validas = []
    for _, r in df.iterrows():
        motivo = ""
        if not r["codigo"]:
            motivo = "Código vacío"
        elif r["nueva_condicion"] not in CONDICIONES_VALIDAS:
            motivo = f"Condición no válida: '{r['nueva_condicion']}'"
        elif r["codigo"] in vistos:
            motivo = "Código duplicado en el archivo"
        if motivo:
            invalidos.append(Resultado(r["fila"], r["codigo"], r["nueva_condicion"], "OMITIDO", motivo))
        else:
            vistos.add(r["codigo"])
            validas.append(r)
    return pd.DataFrame(validas), invalidos


# ---------------------------------------------------------------- navegador
def iniciar_sesion(page: Page, base_url: str, usuario: str, clave: str) -> None:
    page.goto(base_url)
    page.fill("#usuario", usuario)
    page.fill("#clave", clave)
    page.click("#btn-login")
    if page.locator("#login-error").count():
        raise RuntimeError("Credenciales rechazadas por la plataforma")
    page.wait_for_selector("#codigo")


def procesar_fila(page: Page, base_url: str, r: pd.Series, dry_run: bool, reintentos: int = 2) -> Resultado:
    res = Resultado(int(r["fila"]), r["codigo"], r["nueva_condicion"])
    t0 = time.perf_counter()
    for intento in range(1, reintentos + 2):
        try:
            page.goto(f"{base_url}/estudiantes")
            page.fill("#codigo", r["codigo"])
            page.click("#btn-buscar")
            page.wait_for_load_state("domcontentloaded")

            if page.locator("#no-encontrado").count():
                res.estado, res.detalle = "ERROR", "Estudiante no encontrado"
                break

            res.condicion_anterior = page.inner_text("#condicion-actual").strip()
            if res.condicion_anterior == r["nueva_condicion"]:
                res.estado, res.detalle = "SIN CAMBIO", "Ya tenía esa condición"
                break
            if dry_run:
                res.estado, res.detalle = "SIMULADO", f"{res.condicion_anterior} -> {r['nueva_condicion']}"
                break

            page.select_option("#condicion", r["nueva_condicion"])
            page.fill("#observacion", r.get("observacion", ""))
            page.click("#btn-guardar")
            page.wait_for_selector("#resultado")
            ok = "ok" in (page.get_attribute("#resultado", "class") or "")
            res.estado = "OK" if ok else "ERROR"
            res.detalle = page.inner_text("#resultado").strip()
            break
        except PWTimeout as e:
            log.warning("Timeout en %s (intento %s): %s", r["codigo"], intento, e)
            res.estado, res.detalle = "ERROR", f"Timeout tras {intento} intento(s)"
    res.segundos = round(time.perf_counter() - t0, 2)
    return res


# ---------------------------------------------------------------- reporte
def guardar_reporte(resultados: list[Resultado], salida_dir: Path) -> Path:
    salida_dir.mkdir(parents=True, exist_ok=True)
    ruta = salida_dir / f"reporte_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    df = pd.DataFrame(
        [
            {
                "fila_excel": r.fila,
                "codigo": r.codigo,
                "condicion_anterior": r.condicion_anterior,
                "nueva_condicion": r.nueva_condicion,
                "estado": r.estado,
                "detalle": r.detalle,
                "segundos": r.segundos,
            }
            for r in sorted(resultados, key=lambda x: x.fila)
        ]
    )
    resumen = df["estado"].value_counts().rename_axis("estado").reset_index(name="cantidad")
    with pd.ExcelWriter(ruta) as xw:
        df.to_excel(xw, sheet_name="detalle", index=False)
        resumen.to_excel(xw, sheet_name="resumen", index=False)
    return ruta


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--excel", required=True, type=Path)
    ap.add_argument("--salida", default=Path("reportes"), type=Path)
    ap.add_argument("--headed", action="store_true", help="Mostrar el navegador")
    ap.add_argument("--slow-mo", type=int, default=0, help="Milisegundos entre acciones (útil para grabar demos)")
    ap.add_argument("--dry-run", action="store_true", help="Buscar y validar sin guardar cambios")
    ap.add_argument("--channel", default=os.getenv("PW_CHANNEL"), help="p. ej. 'chrome' para usar Chrome instalado")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    base_url = os.getenv("APP_URL", "http://127.0.0.1:5000").rstrip("/")
    usuario = os.getenv("APP_USER", "demo")
    clave = os.getenv("APP_PASSWORD", "demo123")

    validas, resultados = cargar_y_validar(args.excel)
    log.info("Filas válidas: %s | omitidas por validación: %s", len(validas), len(resultados))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=not args.headed, slow_mo=args.slow_mo, channel=args.channel)
        page = browser.new_page()
        iniciar_sesion(page, base_url, usuario, clave)
        for _, fila in validas.iterrows():
            res = procesar_fila(page, base_url, fila, args.dry_run)
            log.info("Fila %s %s -> %s (%s)", res.fila, res.codigo, res.estado, res.detalle)
            resultados.append(res)
        browser.close()

    ruta = guardar_reporte(resultados, args.salida)
    log.info("Reporte generado: %s", ruta)
    errores = sum(r.estado == "ERROR" for r in resultados)
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
