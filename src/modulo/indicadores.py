"""Indicadores del simulacro (Lab 12, E6): resúmenes de los reportes clasificados.

Funciones puras sobre ReporteClasificado (modulo.priorizacion); los niveles de gravedad son GRAVEDADES
del componente de IA (solo se importa la constante del puerto, no el clasificador).
"""
from __future__ import annotations
from collections import Counter
from modulo.ia.puerto import GRAVEDADES
from modulo.priorizacion import ReporteClasificado

SIN_CLASIFICAR = "sin_clasificar"


def reportes_por_gravedad(reportes: list[ReporteClasificado]) -> dict[str, int]:
    """Reportes por gravedad en el orden de GRAVEDADES, y al final los sin clasificar (gravedad None)."""
    conteo = {gravedad: 0 for gravedad in (*GRAVEDADES, SIN_CLASIFICAR)}
    for r in reportes:
        if r.gravedad is None:
            conteo[SIN_CLASIFICAR] += 1
        elif r.gravedad in GRAVEDADES:
            conteo[r.gravedad] += 1
        else:
            raise ValueError(f"gravedad desconocida: {r.gravedad!r}")
    return conteo
def zonas_sin_foto(
    reportes: list[ReporteClasificado], minimo: int = 1
) -> list[tuple[str, int]]:
    """Zonas con al menos `minimo` reportes sin foto, ordenadas por cantidad desc y zona asc."""
    if minimo < 1:
        raise ValueError(f"minimo debe ser al menos 1: {minimo!r}")
    conteo = Counter(r.zona for r in reportes if not r.tiene_foto)
    filtradas = [(zona, cant) for zona, cant in conteo.items() if cant >= minimo]
    return sorted(filtradas, key=lambda par: (-par[1], par[0]))
