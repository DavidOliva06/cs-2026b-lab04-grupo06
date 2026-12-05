"""Orden de atención de reportes por gravedad y antigüedad (priorizacion.reportes_priorizados)."""
from datetime import datetime, timedelta

from borrador_ia.priorizacion_v0 import ReporteClasificado as R
from borrador_ia.priorizacion_v0 import reportes_priorizados

T0 = datetime(2026, 12, 5, 10, 0)


def _hace(minutos: int) -> datetime:
    return T0 - timedelta(minutes=minutos)


def test_mayor_gravedad_va_primero_aunque_sea_mas_reciente():
    leve_viejo = R("Cayma", "d-1", "leve", True, _hace(60))
    grave_nuevo = R("Cercado", "d-2", "grave", True, _hace(1))
    assert reportes_priorizados([leve_viejo, grave_nuevo]) == [grave_nuevo, leve_viejo]


def test_a_igual_gravedad_el_mas_antiguo_va_primero():
    nuevo = R("Cayma", "d-1", "moderado", True, _hace(5))
    viejo = R("Cayma", "d-2", "moderado", True, _hace(30))
    assert reportes_priorizados([nuevo, viejo]) == [viejo, nuevo]


def test_colapso_antes_que_grave():
    grave = R("Cercado", "d-1", "grave", True, _hace(90))
    colapso = R("Cercado", "d-2", "colapso", True, _hace(1))
    assert reportes_priorizados([grave, colapso]) == [colapso, grave]


def test_sin_foto_cuenta_como_leve_y_sin_clasificar_va_al_final():
    sin_foto = R("Cayma", "d-1", "colapso", False, _hace(10))
    leve = R("Cayma", "d-2", "leve", True, _hace(20))
    sin_clasificar = R("Cayma", "d-3", None, True, _hace(99))
    assert reportes_priorizados([sin_clasificar, sin_foto, leve]) == [leve, sin_foto, sin_clasificar]


def test_sin_fecha_va_al_final_de_su_nivel_y_limite_recorta():
    sin_fecha = R("Cayma", "d-1", "grave", True)
    con_fecha = R("Cayma", "d-2", "grave", True, _hace(1))
    leve = R("Cayma", "d-3", "leve", True, _hace(100))
    assert reportes_priorizados([sin_fecha, leve, con_fecha]) == [con_fecha, sin_fecha, leve]
    assert reportes_priorizados([sin_fecha, leve, con_fecha], limite=1) == [con_fecha]
    assert reportes_priorizados([]) == []
