import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bot"))
from updater import cargar_y_validar  # noqa: E402


def test_validacion(tmp_path):
    ruta = tmp_path / "c.xlsx"
    pd.DataFrame(
        [("est-1 ", "retirado", ""), ("EST-1", "Activo", ""), ("", "Activo", ""), ("EST-2", "Suspendido", "")],
        columns=["codigo", "nueva_condicion", "observacion"],
    ).to_excel(ruta, index=False)
    validas, invalidos = cargar_y_validar(ruta)
    assert list(validas["codigo"]) == ["EST-1"]
    assert list(validas["nueva_condicion"]) == ["Retirado"]
    assert {r.detalle.split(":")[0] for r in invalidos} == {"Código duplicado en el archivo", "Código vacío", "Condición no válida"}
