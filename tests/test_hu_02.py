"""HU-02: cola de atención ordenada por gravedad y antigüedad (specs/hu-02/spec.md).

Una prueba por escenario de la spec. Datos ficticios; todas las horas en UTC−5 (Arequipa).
"""
from datetime import datetime, timedelta, timezone

import pytest

from modulo.cola_atencion import SIN_CLASIFICAR, ReporteEnCola, cola_de_atencion
from modulo.ia.puerto import GRAVEDADES
from modulo.priorizacion import PESOS, ReporteClasificado

UTC_5 = timezone(timedelta(hours=-5))
AHORA = datetime(2026, 12, 5, 10, 0, tzinfo=UTC_5)
SISMO = datetime(2026, 12, 5, 3, 30, tzinfo=UTC_5)   # inicio_evento

CERCADO = (-16.3989, -71.5350)
YANAHUARA = (-16.3890, -71.5450)
CAYMA = (-16.3700, -71.5480)
CERRO_COLORADO = (-16.3730, -71.5600)
PAUCARPATA = (-16.4290, -71.4920)
MIRAFLORES = (-16.3950, -71.5200)


def hora(hh_mm: str, dia: str = "2026-12-05") -> datetime:
    return datetime.fromisoformat(f"{dia}T{hh_mm}").replace(tzinfo=UTC_5)


def reporte(id_, zona, gravedad, recibido, ubicacion, *, dispositivo=None, foto=True, creado=None):
    return ReporteEnCola(
        id=id_,
        clasificado=ReporteClasificado(zona, dispositivo or f"d-{id_[2:]}", gravedad, foto),
        ubicacion=ubicacion,
        recibido_en=recibido,
        creado_en=creado,
    )


def pedir(reportes):
    return cola_de_atencion(reportes, AHORA, SISMO)


def ids(seccion):
    return [e.id for e in seccion]


def minutos(seccion):
    return [e.minutos_en_espera for e in seccion]


# --- Coherencia de la tabla de pesos -----------------------------------------


def test_pesos_cubren_las_gravedades_del_clasificador():
    assert set(PESOS) == set(GRAVEDADES)


def test_colapso_pesa_mas_que_grave():
    assert PESOS["colapso"] > PESOS["grave"]


# --- Orden jerárquico ----------------------------------------------------------


def test_mas_graves_primero_y_colapso_antes_que_grave():
    resultado = pedir([
        reporte("R-1", "Cercado", "leve", hora("08:00"), CERCADO),
        reporte("R-2", "Yanahuara", "grave", hora("09:30"), YANAHUARA),
        reporte("R-3", "Cayma", "moderado", hora("09:00"), CAYMA),
        reporte("R-6", "Cerro Colorado", "colapso", hora("09:55"), CERRO_COLORADO),
    ])
    assert ids(resultado.cola) == ["R-6", "R-2", "R-3", "R-1"]
    assert [e.peso for e in resultado.cola] == [8, 4, 2, 1]
    assert [e.posicion for e in resultado.cola] == [1, 2, 3, 4]


def test_a_igual_gravedad_primero_el_que_mas_espera():
    resultado = pedir([
        reporte("R-4", "Paucarpata", "grave", hora("09:50"), PAUCARPATA),
        reporte("R-5", "Miraflores", "grave", hora("08:10"), MIRAFLORES),
    ])
    assert ids(resultado.cola) == ["R-5", "R-4"]
    assert minutos(resultado.cola) == [110, 10]


def test_la_espera_no_hace_pasar_a_un_reporte_menos_grave():
    resultado = pedir([
        reporte("R-50", "Cercado", "leve", hora("04:00"), CERCADO),
        reporte("R-51", "Cayma", "moderado", hora("09:59"), CAYMA),
    ])
    assert ids(resultado.cola) == ["R-51", "R-50"]
    assert minutos(resultado.cola) == [1, 360]


def test_empate_en_gravedad_y_hora_se_resuelve_por_id_y_es_determinista():
    reportes = [
        reporte("R-11", "Cercado", "moderado", hora("09:00"), CERCADO),
        reporte("R-10", "Cercado", "moderado", hora("09:00"), CERCADO),
    ]
    assert ids(pedir(reportes).cola) == ["R-10", "R-11"]
    assert pedir(reportes) == pedir(reportes)


# --- Antigüedad con reportes creados sin señal ---------------------------------


def test_reporte_creado_sin_senal_conserva_el_tiempo_que_espero_en_el_celular():
    resultado = pedir([
        reporte("R-60", "Cayma", "grave", hora("09:00"), CAYMA, creado=hora("07:00")),
        reporte("R-61", "Cercado", "grave", hora("08:00"), CERCADO, creado=hora("08:00")),
    ])
    assert ids(resultado.cola) == ["R-60", "R-61"]
    assert minutos(resultado.cola) == [180, 120]


# --- Caso borde: reportes duplicados -------------------------------------------


@pytest.mark.parametrize("reenvio_primero", [False, True], ids=["en-orden", "reenvio-primero-en-la-lista"])
def test_reporte_reenviado_aparece_una_vez_y_conserva_su_antiguedad(reenvio_primero):
    original = reporte("R-7", "Yanahuara", "grave", hora("08:00"), YANAHUARA)
    reenvio = reporte("R-7", "Yanahuara", "grave", hora("09:40"), YANAHUARA)
    otro = reporte("R-8", "Cayma", "grave", hora("09:00"), CAYMA)
    reportes = [reenvio, otro, original] if reenvio_primero else [original, reenvio, otro]

    resultado = pedir(reportes)

    assert ids(resultado.cola) == ["R-7", "R-8"]
    assert minutos(resultado.cola)[0] == 120


def test_dos_reportes_distintos_del_mismo_dispositivo_son_casos_distintos():
    resultado = pedir([
        reporte("R-12", "Cercado", "moderado", hora("09:10"), CERCADO, dispositivo="d-9"),
        reporte("R-13", "Cercado", "grave", hora("09:20"), CERCADO, dispositivo="d-9"),
    ])
    assert ids(resultado.cola) == ["R-13", "R-12"]


# --- Caso borde: coordenadas fuera de Arequipa ---------------------------------


@pytest.mark.parametrize("latitud, longitud, lugar, cola, fuera", [
    (-12.0464, -77.0428, "Lima", ["R-21"], ["R-20"]),
    (-13.5320, -71.9675, "Cusco", ["R-21"], ["R-20"]),
    (-18.0146, -70.2536, "Tacna", ["R-21"], ["R-20"]),
    (16.3989, 71.5350, "Arequipa con los signos invertidos", ["R-21"], ["R-20"]),
    (-17.0280, -71.6950, "Mollendo (Islay)", ["R-20", "R-21"], []),
    (-17.30, -71.5350, "Borde sur exacto de la región", ["R-20", "R-21"], []),
])
def test_fuera_de_arequipa_no_entra_a_la_cola_pero_se_muestra_aparte(latitud, longitud, lugar, cola, fuera):
    resultado = pedir([
        reporte("R-20", "Sin zona", "colapso", hora("07:00"), (latitud, longitud)),
        reporte("R-21", "Cercado", "leve", hora("09:00"), CERCADO),
    ])
    assert ids(resultado.cola) == cola, lugar
    assert ids(resultado.fuera_de_region) == fuera, lugar


# --- Seguridad -------------------------------------------------------------------


def test_reporte_sin_foto_no_se_adelanta_pero_un_colapso_sin_foto_se_revisa_primero():
    # Escenario cambiado en la revisión del PR (IA-3): antes esperaba la cola R-31, R-30.
    resultado = pedir([
        reporte("R-30", "Cayma", "colapso", hora("07:00"), CAYMA, foto=False),
        reporte("R-32", "Cayma", "grave", hora("08:00"), CAYMA, foto=False),
        reporte("R-31", "Cercado", "moderado", hora("09:45"), CERCADO),
    ])
    assert ids(resultado.por_revisar) == ["R-30"]
    assert (resultado.por_revisar[0].gravedad, resultado.por_revisar[0].peso) == ("colapso", 1)
    assert ids(resultado.cola) == ["R-31", "R-32"]
    assert resultado.cola[1].peso == 1


def test_reloj_del_celular_manipulado_no_da_ventaja_fuera_de_los_limites():
    resultado = pedir([
        reporte("R-62", "Cercado", "leve", hora("09:50"), CERCADO, creado=hora("00:00", dia="2020-01-01")),
        reporte("R-63", "Yanahuara", "grave", hora("09:50"), YANAHUARA),
        reporte("R-64", "Cayma", "moderado", hora("09:00"), CAYMA, creado=hora("12:00")),
    ])
    assert ids(resultado.cola) == ["R-63", "R-64", "R-62"]
    assert minutos(resultado.cola) == [10, 60, 390]


def test_reporte_sin_clasificar_se_marca_para_revision_encima_de_la_cola():
    resultado = pedir([
        reporte("R-40", "Cercado", None, hora("08:00"), CERCADO),
        reporte("R-41", "Cercado", "leve", hora("09:00"), CERCADO),
        reporte("R-42", "Cayma", "colapso", hora("09:30"), CAYMA),
    ])
    assert ids(resultado.por_revisar) == ["R-40"]
    assert SIN_CLASIFICAR == "sin clasificar"
    assert resultado.por_revisar[0].gravedad == SIN_CLASIFICAR
    assert resultado.por_revisar[0].minutos_en_espera == 120
    assert ids(resultado.cola) == ["R-42", "R-41"]
    texto = repr(resultado).lower()
    assert "segura" not in texto and "habitable" not in texto


@pytest.mark.parametrize("campo, donde", [("recibido", "R-70"), ("creado", "R-70"), ("ahora", "ahora"),
                                          ("inicio_evento", "inicio_evento")])
def test_fecha_sin_zona_horaria_se_rechaza_con_mensaje_claro(campo, donde):
    # Escenario agregado en la revisión del PR (IA-2).
    sin_zona = {"recibido": hora("09:00"), "creado": hora("08:55"), "ahora": AHORA, "inicio_evento": SISMO}
    sin_zona[campo] = sin_zona[campo].replace(tzinfo=None)
    r70 = reporte("R-70", "Cercado", "grave", sin_zona["recibido"], CERCADO, creado=sin_zona["creado"])
    with pytest.raises(ValueError, match="zona horaria") as error:
        cola_de_atencion([r70], sin_zona["ahora"], sin_zona["inicio_evento"])
    assert donde in str(error.value)
