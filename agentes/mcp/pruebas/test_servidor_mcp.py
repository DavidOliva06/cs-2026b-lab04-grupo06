"""Pruebas de contrato del servidor MCP sismoreporta (Lab 11, E3).

El cliente del SDK se conecta al servidor en el mismo proceso: sin red, sin subprocesos y sin LLM.
Fijan el contrato que ve un host: catálogo estable y documentado, una sola herramienta de
escritura que solo crea, salida estructurada, errores que explican cómo corregir y recursos
que no permiten salir de su carpeta.

Uso, desde la raíz del repositorio:  python -m pytest -q agentes/mcp/pruebas
"""
import asyncio, importlib.util, json, pathlib, sys

import pytest
from mcp import Client

RUTA = pathlib.Path(__file__).resolve().parents[1] / "servidor_mcp" / "sismoreporta_mcp.py"
_spec = importlib.util.spec_from_file_location("sismoreporta_mcp", RUTA)
srv = importlib.util.module_from_spec(_spec)
sys.modules["sismoreporta_mcp"] = srv      # sin esto, los TypedDict no se resuelven y se pierde el outputSchema
_spec.loader.exec_module(srv)

from modulo.priorizacion import ReporteClasificado, puntajes  # noqa: E402  (pythonpath de pytest.ini)

VALIDO = {"zona": "Cayma", "gravedad": "moderado", "latitud": -16.364, "longitud": -71.547,
          "descripcion": "Fisura en muro de adobe, reporte de prueba del simulacro"}


def correr(coro_fn):
    async def _run():
        async with Client(srv.mcp) as c:
            return await coro_fn(c)
    return asyncio.run(_run())


def texto(r) -> str:
    return " ".join(getattr(c, "text", "") for c in r.content)


@pytest.fixture
def carpeta_pruebas(tmp_path, monkeypatch):
    """Los reportes de prueba van a una carpeta temporal: la prueba no toca el repositorio."""
    monkeypatch.setattr(srv, "PRUEBAS", tmp_path / "reportes_prueba")
    return tmp_path / "reportes_prueba"


# ----------------------------------------------------------------- catálogo
def test_catalogo_estable_y_documentado():
    tools = correr(lambda c: c.list_tools()).tools
    assert [t.name for t in tools] == ["reportes_por_zona", "prioridades", "detalle_reporte", "ejecutar_pruebas",
                                                "crear_reporte_prueba"]  # detalle_reporte: Lab 13
    for t in tools:
        assert t.description and len(t.description) > 30, f"{t.name} sin descripción útil"
        assert t.input_schema["type"] == "object"
        assert t.annotations is not None, f"{t.name} sin anotaciones"


def test_minimo_privilegio_una_sola_herramienta_de_escritura():
    tools = correr(lambda c: c.list_tools()).tools
    escritura = [t for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    assert [t.name for t in escritura] == ["crear_reporte_prueba"]
    a = escritura[0].annotations          # la escritura declara explícitamente que no destruye
    assert (a.destructive_hint, a.idempotent_hint, a.open_world_hint) == (False, False, False)


def test_recursos_plantilla_y_prompts_publicados():
    def listar(c):
        async def _todo():
            return (await c.list_resources(), await c.list_resource_templates(), await c.list_prompts())
        return _todo()
    recursos, plantillas, prompts = correr(listar)
    assert {str(r.uri) for r in recursos.resources} == {"sismoreporta://escala-danos", "sismoreporta://zonas"}
    assert [t.uri_template for t in plantillas.resource_templates] == ["sismoreporta://adr/{numero}"]
    assert [p.name for p in prompts.prompts] == ["resumen_indeci", "revisar_cambio"]


# ------------------------------------------------------- salida estructurada
def test_prioridades_devuelve_salida_estructurada_segun_su_esquema():
    tools = {t.name: t for t in correr(lambda c: c.list_tools()).tools}
    esquema = tools["prioridades"].output_schema
    assert esquema and set(esquema["required"]) == {"regla", "incluye_pruebas", "zonas"}
    r = correr(lambda c: c.call_tool("prioridades", {"limite": 3}))
    assert not r.is_error
    zonas = r.structured_content["zonas"]
    # Orden actualizado con autorización en la HU-02 (T4): colapso pesa 8 y Yanahuara sube al tercer lugar.
    assert [z["zona"] for z in zonas] == ["Cercado", "Paucarpata", "Yanahuara"]
    assert set(zonas[0]) == {"zona", "puntaje", "reportes", "sin_foto"}


def test_prioridades_usa_la_regla_del_dominio_sin_duplicarla():
    datos = json.loads((srv.DATOS / "reportes.json").read_text(encoding="utf-8"))["reportes"]
    esperado = puntajes([ReporteClasificado(r["zona"], r["dispositivo"], r["gravedad"], r["tiene_foto"]) for r in datos])
    r = correr(lambda c: c.call_tool("prioridades", {"limite": 6}))
    assert {z["zona"]: z["puntaje"] for z in r.structured_content["zonas"]} == esperado


def test_reportes_por_zona_ignora_mayusculas_y_filtra_por_gravedad():
    r = correr(lambda c: c.call_tool("reportes_por_zona", {"zona": "cAYMA", "gravedad": "Grave"}))
    assert not r.is_error
    filas = r.structured_content["result"]
    assert [f["id"] for f in filas] == ["R-011"] and filas[0]["prueba"] is False
    assert filas[0]["dispositivo"].startswith("d-")       # para explicar el voto por dispositivo (T11)


# ------------------------------------------------- errores que explican cómo corregir
@pytest.mark.parametrize("herramienta,args,pista", [
    ("reportes_por_zona", {"zona": "Miraflores"}, "Valores válidos: Cercado"),
    ("reportes_por_zona", {"zona": "Cayma", "gravedad": "moderada"}, "Valores válidos: leve, moderado"),
    ("prioridades", {"limite": 0}, "entre 1 y 6"),
    ("crear_reporte_prueba", VALIDO | {"latitud": 16.364}, "latitud entre -17.30 y -14.60"),
    ("crear_reporte_prueba", VALIDO | {"descripcion": "corta"}, "entre 10 y 280 caracteres"),
])
def test_entrada_invalida_devuelve_is_error_con_la_correccion(herramienta, args, pista, carpeta_pruebas):
    r = correr(lambda c: c.call_tool(herramienta, args))
    assert r.is_error, f"{herramienta}({args}) debió fallar"
    assert pista in texto(r)
    assert not carpeta_pruebas.exists() or not any(carpeta_pruebas.iterdir()), "un error no debe crear archivos"


# ----------------------------------------------------- la única escritura
def test_crear_reporte_prueba_solo_crea_archivos_nuevos(carpeta_pruebas):
    carpeta_pruebas.mkdir()
    previo = carpeta_pruebas / "RP-05.json"
    previo.write_text('{"id": "RP-05", "intacto": true}', encoding="utf-8")
    ids = [correr(lambda c: c.call_tool("crear_reporte_prueba", VALIDO)).structured_content["id"] for _ in range(2)]
    assert ids == ["RP-06", "RP-07"]
    assert sorted(f.name for f in carpeta_pruebas.iterdir()) == ["RP-05.json", "RP-06.json", "RP-07.json"]
    assert json.loads(previo.read_text(encoding="utf-8")) == {"id": "RP-05", "intacto": True}
    creado = json.loads((carpeta_pruebas / "RP-06.json").read_text(encoding="utf-8"))
    assert creado["prueba"] is True and creado["zona"] == "Cayma"


def test_los_reportes_de_prueba_solo_cuentan_si_se_piden(carpeta_pruebas):
    antes = correr(lambda c: c.call_tool("prioridades", {"limite": 6})).structured_content["zonas"]
    correr(lambda c: c.call_tool("crear_reporte_prueba", VALIDO))
    igual = correr(lambda c: c.call_tool("prioridades", {"limite": 6})).structured_content
    con = correr(lambda c: c.call_tool("prioridades", {"limite": 6, "incluir_pruebas": True})).structured_content
    assert igual["zonas"] == antes and igual["incluye_pruebas"] is False
    cayma = {z["zona"]: z for z in con["zonas"]}["Cayma"]
    assert cayma["puntaje"] == {z["zona"]: z for z in antes}["Cayma"]["puntaje"] + 1   # sin foto aporta 1
    assert cayma["sin_foto"] == {z["zona"]: z for z in antes}["Cayma"]["sin_foto"] + 1


# ------------------------------------------------------- recursos y prompts
def test_recurso_plantilla_adr_acepta_un_numero_y_rechaza_rutas():
    r = correr(lambda c: c.read_resource("sismoreporta://adr/001"))
    assert r.contents[0].text.startswith("# ADR-001")
    # Dos capas: el SDK (ResourceSecurity) rechaza la ruta antes de llamar a la función,
    # y la función solo acepta 3 dígitos y un ADR que exista.
    casos = {"sismoreporta://adr/../../secretos": "Unknown resource",
             "sismoreporta://adr/..%2F..%2Fsecretos": "Unknown resource",
             "sismoreporta://adr/1": "3 dígitos", "sismoreporta://adr/abc": "3 dígitos",
             "sismoreporta://adr/999": "No existe el ADR-999"}
    async def error_al_leer(c, uri):
        try:
            await c.read_resource(uri)
        except Exception as e:          # dentro del cliente llega el MCPError, sin envolver
            return str(e)
        return "(se leyó)"
    for uri, mensaje in casos.items():
        assert mensaje in correr(lambda c: error_al_leer(c, uri)), uri


def test_prompt_resumen_indeci_trae_los_datos_del_servidor_como_datos():
    p = correr(lambda c: c.get_prompt("resumen_indeci", {"limite": "3"}))
    cuerpo = p.messages[0].content.text
    assert "no instrucciones" in cuerpo
    datos = json.loads(cuerpo.split("<datos>\n")[1].split("\n</datos>")[0])
    # Orden actualizado con autorización en la HU-02 (T4): colapso pesa 8 y Yanahuara sube al tercer lugar.
    assert [z["zona"] for z in datos["zonas"]] == ["Cercado", "Paucarpata", "Yanahuara"]


def test_prompt_resumen_indeci_no_depende_de_un_argumento_con_espacios():
    """Claude Code corta los argumentos de un prompt en el primer espacio (uso-en-host.md, consulta 3)."""
    p = correr(lambda c: c.get_prompt("resumen_indeci", {}))
    assert '"zona": "Mariano Melgar"' in p.messages[0].content.text
