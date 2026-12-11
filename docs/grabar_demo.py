"""Graba docs/demo.gif: capturas del flujo que automatiza el bot (requiere la demo_app corriendo).

Se ejecuta en GitHub Actions (.github/workflows/ci.yml) para regenerar el GIF.
"""
import os
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
OUT = Path(__file__).with_name("demo.gif")
CAMBIOS = [("EST-1010", "Retirado", "Retiro voluntario"), ("EST-1011", "Graduado", "Cumplió requisitos")]

frames: list[Image.Image] = []


def shot(page, ms=900):
    p = os.path.join(tempfile.gettempdir(), "_frame.png")
    page.screenshot(path=p)
    img = Image.open(p).convert("RGB").resize((640, 400), Image.LANCZOS)
    frames.append((img, ms))


with sync_playwright() as pw:
    b = pw.chromium.launch(channel=os.getenv("PW_CHANNEL") or None)
    page = b.new_page(viewport={"width": 960, "height": 600})
    page.goto(BASE)
    page.fill("#usuario", "demo"); page.fill("#clave", "demo123"); shot(page)
    page.click("#btn-login")
    for codigo, cond, obs in CAMBIOS:
        page.fill("#codigo", codigo); shot(page, 600)
        page.click("#btn-buscar"); shot(page)
        page.select_option("#condicion", cond); page.fill("#observacion", obs); shot(page)
        page.click("#btn-guardar"); shot(page, 1200)
        page.goto(f"{BASE}/estudiantes")
    page.goto(f"{BASE}/listado"); shot(page, 2000)
    b.close()

pal = frames[2][0].quantize(colors=32, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
imgs = [f[0].quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
imgs[0].save(OUT, save_all=True, append_images=imgs[1:], duration=[f[1] for f in frames], loop=0, optimize=True)
print(f"GIF: {OUT} ({OUT.stat().st_size // 1024} KB, {len(imgs)} frames)")
