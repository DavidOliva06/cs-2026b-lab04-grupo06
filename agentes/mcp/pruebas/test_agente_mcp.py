"""Pruebas del agente del Lab 10 conectado por MCP (Lab 11, E4), sin LLM.

El servidor corre de verdad en otro proceso, detrás del espía de stdio: así se prueba también
que el espía no altera los mensajes. Las decisiones del "modelo" están escritas en la prueba.
"""
import json, pathlib, sys

import pytest

MCP = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(MCP.parent), str(MCP / "agente")]
import consultar  # noqa: E402
from agente.politica import Politica  # noqa: E402

CREAR = {"zona": "Cercado", "gravedad": "moderado", "latitud": -16.399, "longitud": -71.537,
         "descripcion": "Vivienda con daño moderado confirmada por la brigada"}


@pytest.fixture(scope="module")
def h(tmp_path_factory):
    with consultar.conectar(tmp_path_factory.mktemp("espia") / "mcp_trafico.jsonl") as herramientas:
        yield herramientas


def test_el_adaptador_descubre_el_catalogo_y_la_escritura_por_las_anotaciones(h):
    assert list(h.catalogo()) == ["reportes_por_zona", "prioridades", "detalle_reporte", "ejecutar_pruebas",
                                  "crear_reporte_prueba",
                                  "leer_recurso"]
    assert h.herramientas_de_escritura() == {"crear_reporte_prueba"}
    assert h.catalogo()["prioridades"].startswith("prioridades(limite, incluir_pruebas): Ranking de zonas")


def test_el_adaptador_entrega_errores_y_recursos_como_observaciones(h):
    assert h.reportes_por_zona(zona="Lima").startswith("ERROR: ")
    assert "Valores válidos" in h.reportes_por_zona(zona="Lima")
    assert h.leer_recurso(uri="sismoreporta://escala-danos").startswith("# Escala de daños")
    assert h.leer_recurso(uri="sismoreporta://adr/../../x").startswith("ERROR: ")
    assert json.loads(h.prioridades(limite=1))["zonas"][0]["zona"] == "Cercado"


def test_politica_ampliada_pide_aprobacion_solo_para_la_escritura():
    pedidas = []
    def aprobador(args):
        pedidas.append(args)
        return False
    aprobador.ultimo_motivo = "coordenadas sin confirmar"
    p = Politica(herramientas_permitidas={"prioridades", "crear_reporte_prueba"}, aprobar_edicion=aprobador,
                 requieren_aprobacion={"crear_reporte_prueba"})
    assert p.evaluar("prioridades", {"limite": 3}, 1).permitido and not pedidas
    d = p.evaluar("crear_reporte_prueba", CREAR, 2)
    assert not d.permitido and d.aprobacion == "n" and "Motivo: coordenadas sin confirmar" in d.motivo
    assert pedidas == [{"herramienta": "crear_reporte_prueba", "args": CREAR}]
    sin_humano = Politica(herramientas_permitidas={"crear_reporte_prueba"}, requieren_aprobacion={"crear_reporte_prueba"})
    assert not sin_humano.evaluar("crear_reporte_prueba", CREAR, 1).permitido


def test_extremo_a_extremo_error_corregido_y_escritura_aprobada(tmp_path, monkeypatch):
    monkeypatch.setattr(consultar, "TRABAJO", tmp_path / "reportes_prueba")
    tray, trazas = tmp_path / "tray", tmp_path / "trazas"
    tray.mkdir()
    decisiones = [
        {"pensamiento": "ver prioridades", "accion": "prioridades", "args": {"limite": 1}},
        {"pensamiento": "crear", "accion": "crear_reporte_prueba", "args": CREAR | {"latitud": 16.399}},
        {"pensamiento": "corrijo el signo", "accion": "crear_reporte_prueba", "args": CREAR},
        {"pensamiento": "comparar", "accion": "prioridades", "args": {"limite": 1, "incluir_pruebas": True}},
        {"pensamiento": "listo", "final": "Cercado pasa de 15 a 16"},
    ]
    (tray / "agente.json").write_text(json.dumps(decisiones), encoding="utf-8")
    (tray / "aprobaciones_agente.json").write_text(json.dumps([{"respuesta": "s"}, {"respuesta": "s"}]), encoding="utf-8")
    assert consultar.ejecutar("grabado", "prueba", tray=tray, trazas=trazas) == "Cercado pasa de 15 a 16"
    assert [f.name for f in (tmp_path / "reportes_prueba").iterdir()] == ["RP-01.json"]
    eventos = [json.loads(l) for l in open(trazas / "agente.jsonl", encoding="utf-8")]
    assert [e["respuesta"] for e in eventos if e["tipo"] == "aprobacion"] == ["s", "s"]
    observaciones = [e["observacion"] for e in eventos if e.get("accion") == "crear_reporte_prueba"]
    assert observaciones[0].startswith("ERROR: ") and '"id": "RP-01"' in observaciones[1]
    trafico = [json.loads(l) for l in open(trazas / "mcp_trafico.jsonl", encoding="utf-8")]
    metodos = [t["mensaje"].get("method") for t in trafico if t["sentido"] == "host->servidor"]
    assert metodos[:2] == ["server/discover", "tools/list"] and metodos.count("tools/call") == 4


@pytest.mark.skipif(not (MCP / "trayectorias" / "consulta" / "agente.json").exists(), reason="sin trayectoria grabada")
@pytest.mark.parametrize("etiqueta", ["consulta", "optimizado"])
def test_las_trayectorias_grabadas_se_reproducen(etiqueta, tmp_path, monkeypatch):
    tray = MCP / "trayectorias" / etiqueta
    if not (tray / "agente.json").exists():
        pytest.skip(f"sin trayectoria {etiqueta}")
    monkeypatch.setattr(consultar, "TRABAJO", tmp_path / "reportes_prueba")
    consulta = consultar.CONSULTA + (consultar.PRUEBA_DE_ERROR if etiqueta == "optimizado" else "")
    respuesta = consultar.ejecutar("grabado", etiqueta, consulta, tray=tray, trazas=tmp_path / "trazas")
    assert respuesta != "(sin respuesta final)"
    creados = [json.loads(f.read_text(encoding="utf-8")) for f in (tmp_path / "reportes_prueba").glob("RP-*.json")]
    assert creados and all(r["prueba"] for r in creados)
