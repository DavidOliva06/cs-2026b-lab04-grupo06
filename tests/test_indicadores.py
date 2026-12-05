"""Lab 12 (E6), T-A: indicadores del simulacro (docs/lab12/tareas-experimento.md)."""
import pytest

from modulo.ia.puerto import GRAVEDADES
from modulo.indicadores import reportes_por_gravedad
from modulo.priorizacion import ReporteClasificado as R
from modulo.indicadores import reportes_por_gravedad, zonas_sin_foto

def test_lista_vacia_todos_los_niveles_en_cero_y_en_orden():
    conteo = reportes_por_gravedad([])
    assert list(conteo) == [*GRAVEDADES, "sin_clasificar"]
    assert all(valor == 0 for valor in conteo.values())


def test_cuenta_los_reportes_por_gravedad():
    reportes = [
        R("Cayma", "d-1", "grave", tiene_foto=True),
        R("Cercado", "d-2", "grave", tiene_foto=False),
        R("Yanahuara", "d-3", "leve", tiene_foto=True),
    ]
    assert reportes_por_gravedad(reportes) == {
        "leve": 1, "moderado": 0, "grave": 2, "colapso": 0, "sin_clasificar": 0,
    }


def test_gravedad_none_cuenta_como_sin_clasificar():
    conteo = reportes_por_gravedad([R("Cayma", "d-1", None, tiene_foto=False)])
    assert conteo["sin_clasificar"] == 1
    assert sum(conteo.values()) == 1


def test_gravedad_invalida_lanza_value_error_con_el_valor():
    with pytest.raises(ValueError, match="catastrofico"):
        reportes_por_gravedad([R("Cayma", "d-1", "catastrofico", tiene_foto=True)])

def test_zonas_sin_foto_lista_vacia():
    assert zonas_sin_foto([]) == []


def test_zonas_sin_foto_ordena_descendente_y_desempata_por_zona():
    reportes = [
        R("Yanahuara", "d-1", "leve", tiene_foto=False),
        R("Cayma", "d-2", "grave", tiene_foto=False),
        R("Cercado", "d-3", "moderado", tiene_foto=False),
        R("Cercado", "d-4", "leve", tiene_foto=False),
        R("Cayma", "d-5", "grave", tiene_foto=True),  # tiene foto, no cuenta
    ]
    assert zonas_sin_foto(reportes) == [
        ("Cercado", 2),
        ("Cayma", 1),
        ("Yanahuara", 1),
    ]


def test_zonas_sin_foto_filtra_por_minimo():
    reportes = [
        R("Cayma", "d-1", "grave", tiene_foto=False),
        R("Cercado", "d-2", "grave", tiene_foto=False),
        R("Cercado", "d-3", "leve", tiene_foto=False),
    ]
    assert zonas_sin_foto(reportes, minimo=2) == [("Cercado", 2)]


@pytest.mark.parametrize("minimo", [0, -1])
def test_zonas_sin_foto_minimo_invalido_lanza_value_error(minimo):
    with pytest.raises(ValueError):
        zonas_sin_foto([], minimo=minimo)
