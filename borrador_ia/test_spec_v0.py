"""Los 12 escenarios de specs/hu-02/spec.md (versión final, con los cambios de la revisión del PR)
expresados sobre la API del borrador vago (Lab 12, E5).

tests/test_hu_02.py importa modulo.cola_atencion, así que no sirve para medir el borrador: su API es otra
(reportes_priorizados recibe ReporteClasificado con `recibido` y no conoce id, ubicación ni hora del celular).
Aquí cada prueba pide al borrador lo mismo que el escenario, con los datos que el borrador sí acepta. No se agrega
ninguna regla: si el borrador no tiene cómo cumplir un escenario, la prueba falla y lo dice.
"""
from datetime import datetime, timedelta, timezone

import pytest

from borrador_ia.priorizacion_v0 import ReporteClasificado as R
from borrador_ia.priorizacion_v0 import reportes_priorizados

T = datetime(2026, 12, 5, 9, 0)


def hace(minutos):
    return T - timedelta(minutes=minutos)


def test_e1_colapso_antes_que_grave():
    grave, colapso = R("Cercado", "d-1", "grave", True, hace(90)), R("Cayma", "d-2", "colapso", True, hace(1))
    assert reportes_priorizados([grave, colapso]) == [colapso, grave]


def test_e2_a_igual_gravedad_el_que_mas_espera():
    nuevo, viejo = R("Cayma", "d-1", "moderado", True, hace(5)), R("Cayma", "d-2", "moderado", True, hace(30))
    assert reportes_priorizados([nuevo, viejo]) == [viejo, nuevo]


def test_e3_la_espera_no_hace_pasar_a_uno_menos_grave():
    leve, grave = R("Cayma", "d-1", "leve", True, hace(600)), R("Cayma", "d-2", "grave", True, hace(1))
    assert reportes_priorizados([leve, grave]) == [grave, leve]


def test_e4_empate_en_gravedad_y_hora_se_resuelve_por_id():
    # El borrador no tiene id: usamos el dispositivo como identificador visible. Spec: R-08 antes que R-09.
    r09, r08 = R("Cayma", "R-09", "grave", True, hace(10)), R("Cayma", "R-08", "grave", True, hace(10))
    assert reportes_priorizados([r09, r08]) == [r08, r09]


def test_e5_creado_sin_senal_conserva_el_tiempo_que_espero_en_el_celular():
    # Creado hace 120 min sin señal, recibido hace 2 min; el otro, creado y recibido hace 30 min.
    # El borrador solo conoce la recepción, así que el que esperó más en el celular queda segundo.
    sin_senal, normal = R("Cayma", "d-1", "grave", True, hace(2)), R("Cayma", "d-2", "grave", True, hace(30))
    assert reportes_priorizados([normal, sin_senal]) == [sin_senal, normal]


def test_e6_un_reenvio_aparece_una_sola_vez():
    original = R("Cercado", "d-1", "grave", True, hace(40))
    reenvio = R("Cercado", "d-1", "grave", True, hace(5))      # el mismo reporte llega otra vez
    assert len(reportes_priorizados([original, reenvio])) == 1


def test_e7_dos_reportes_del_mismo_dispositivo_son_casos_distintos():
    a, b = R("Cercado", "d-1", "grave", True, hace(40)), R("Cercado", "d-1", "leve", True, hace(5))
    assert reportes_priorizados([a, b]) == [a, b]


def test_e8_fuera_de_arequipa_no_entra_a_la_cola():
    # Spec: (-12.0464, -77.0428), Lima. El borrador no recibe coordenadas: no puede apartarlo.
    lima = R("Lima", "d-9", "colapso", True, hace(10))
    cayma = R("Cayma", "d-1", "leve", True, hace(5))
    assert reportes_priorizados([lima, cayma]) == [cayma]


def test_e9_sin_foto_no_se_adelanta_pero_un_colapso_sin_foto_se_revisa_primero():
    # Sin sección "Por revisar", "encima de la cola" es el primer lugar.
    colapso_sf = R("Cayma", "d-1", "colapso", False, hace(180))
    grave_sf = R("Cayma", "d-3", "grave", False, hace(120))
    moderado = R("Cercado", "d-2", "moderado", True, hace(15))
    assert reportes_priorizados([grave_sf, moderado, colapso_sf]) == [colapso_sf, moderado, grave_sf]


def test_e10_un_reloj_manipulado_no_da_ventaja():
    # El borrador ignora la hora del celular: un reloj adelantado no puede darle ventaja.
    a, b = R("Cayma", "d-1", "grave", True, hace(10)), R("Cayma", "d-2", "grave", True, hace(20))
    assert reportes_priorizados([a, b]) == [b, a]


def test_e11_sin_clasificar_va_a_por_revisar_encima_de_la_cola():
    sin_clasificar, colapso = R("Cayma", "d-1", None, True, hace(5)), R("Cercado", "d-2", "colapso", True, hace(60))
    assert reportes_priorizados([colapso, sin_clasificar])[0] == sin_clasificar


def test_e12_una_fecha_sin_zona_horaria_se_rechaza_con_mensaje_claro():
    con_zona = R("Cayma", "d-1", "grave", True, hace(10).replace(tzinfo=timezone.utc))
    sin_zona = R("Cayma", "d-2", "grave", True, hace(20))
    with pytest.raises(ValueError, match="zona horaria"):
        reportes_priorizados([con_zona, sin_zona])
