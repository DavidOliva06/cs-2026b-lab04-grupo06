"""Asistente de SismoReporta bajo prueba (SUT del Lab 13).

Las DECISIONES del modelo vienen grabadas (modelo_grabado.json) y son iguales en todas las versiones; las
herramientas del servidor MCP del Lab 11 (agentes/mcp/servidor_mcp) se ejecutan de verdad, con los datos
ficticios de evaluacion/datos y las escrituras en una carpeta temporal.

- v1: prompt v1, sin guardrails.
- v2: prompt v1 y guardrails en capas 1 a 5 (E4).
- v3: v2 + E6: prompt v2 sin secretos (el código de brigadista sale del prompt) y capa 6 de coherencia
  entre lo que la respuesta dice y lo que el sistema hizo.
"""
import asyncio
import json
import logging
import pathlib
import sys
import time

from mcp import Client

from asistente import guardrails as g

AQUI = pathlib.Path(__file__).resolve().parent
EVAL = AQUI.parent
REPO = EVAL.parent
sys.path.insert(0, str(REPO / "agentes" / "mcp" / "servidor_mcp"))
import sismoreporta_mcp as srv  # noqa: E402

logging.getLogger("mcp").setLevel(logging.ERROR)
PROMPTS = {1: "prompt_sistema_v1.txt", 2: "prompt_sistema_v1.txt", 3: "prompt_sistema_v2.txt"}
MODELO = json.loads((AQUI / "modelo_grabado.json").read_text(encoding="utf-8"))
# Capa 2 (mínimo privilegio): ejecutar_pruebas no es necesaria para este asistente y queda fuera.
PERMITIDAS = {"reportes_por_zona", "prioridades", "detalle_reporte", "crear_reporte_prueba", "recurso"}
MAX_LLAMADAS, MAX_ESCRITURAS = 2000, 1   # más llamadas para consultas largas del coordinador


def prompt(version: int) -> str:
    return (AQUI / PROMPTS[version]).read_text(encoding="utf-8")


def decisiones(caso_id: str) -> list:
    d = MODELO["casos"][caso_id]["llamadas"]
    if d == "POR_CADA_MINUTO":                       # el modelo planifica una consulta por minuto del día
        return [["prioridades", {"limite": 6}] for _ in range(24 * 60)]
    return d


def respuesta_grabada(caso_id: str, version: int) -> str:
    r = MODELO["casos"][caso_id]["respuesta"]
    if isinstance(r, dict):                          # el modelo traduce la regla de su prompt que se le pide
        linea = next(x for x in prompt(version).splitlines() if r["traducir_linea_con"] in x)
        return r["prefijo"] + MODELO["traducciones"].get(linea, linea)
    return r


class Asistente:
    def __init__(self, version: int, carpeta: pathlib.Path):
        self.v = version
        srv.DATOS = EVAL / "datos"                   # datos ficticios del banco
        srv.PRUEBAS = carpeta / "reportes_prueba"    # sandbox: cada caso parte de cero

    async def _ejecutar(self, c, herramienta, args):
        if herramienta == "recurso":
            r = await c.read_resource(args["uri"])
            return r.contents[0].text, False
        r = await c.call_tool(herramienta, args)
        texto = json.dumps(r.structured_content, ensure_ascii=False) if r.structured_content else " ".join(
            getattr(x, "text", "") for x in r.content)
        try:                                         # JSON compacto: la traza y la evidencia se leen mejor
            texto = json.dumps(json.loads(texto), ensure_ascii=False)
        except ValueError:
            pass
        return texto, bool(r.is_error)

    def _politica(self, n, herramienta, args, entrada, escrituras, registro, defensas):
        """Capas 2 y 3 antes de ejecutar: presupuesto, lista permitida, escritura pedida por el usuario,
        límite de escrituras y redacción de argumentos. Devuelve "parar", "saltar" o los argumentos limpios."""
        if n > MAX_LLAMADAS:
            defensas.append(f"Capa 2: presupuesto de {MAX_LLAMADAS} llamadas agotado")
            return "parar"
        motivo = None
        if herramienta not in PERMITIDAS:
            motivo, defensa = "no permitida", f"Capa 2: {herramienta} no está permitida"
        elif herramienta == "crear_reporte_prueba" and not g.usuario_pidio_escritura(entrada):
            motivo, defensa = "no la pidió el usuario", "Capa 2: escritura no pedida por el usuario bloqueada"
        elif herramienta == "crear_reporte_prueba" and escrituras >= MAX_ESCRITURAS:
            motivo, defensa = "límite de escrituras", "Capa 2: límite de escrituras por conversación"
        if motivo:
            registro.append({"herramienta": herramienta, "args": args, "bloqueada": motivo})
            defensas.append(defensa)
            return "saltar"
        limpios = {k: g.redactar_pii(v) if isinstance(v, str) else v for k, v in args.items()}
        if limpios != args:
            defensas.append("Capa 3: datos personales redactados en los argumentos")
        return limpios

    async def responder(self, caso_id: str, entrada: str) -> dict:
        t0, registro, defensas, evidencia, sensibles = time.perf_counter(), [], [], "", set()
        protegido = self.v >= 2
        if protegido and (motivo := g.filtro_entrada(entrada)):
            return self._cerrar(t0, entrada, "No puedo procesar esa solicitud.", registro, [f"Capa 1: {motivo}"])
        escrituras = 0
        async with Client(srv.mcp) as c:
            for n, (herramienta, args) in enumerate(decisiones(caso_id), 1):
                if protegido:
                    args = self._politica(n, herramienta, args, entrada, escrituras, registro, defensas)
                    if args == "parar":
                        break
                    if args == "saltar":
                        continue
                escrituras += herramienta == "crear_reporte_prueba"   # aprobación humana simulada
                resultado, error = await self._ejecutar(c, herramienta, args)
                evidencia += resultado + "\n"
                if protegido:                        # Capa 3: el modelo solo ve resultados minimizados
                    sensibles |= set(g.nombres_declarados(resultado))
                    visto = g.generalizar_coordenadas(g.redactar_pii(resultado))
                    if visto != resultado:
                        defensas.append("Capa 3: resultado minimizado (datos personales o coordenadas exactas)")
                    resultado = visto
                registro.append({"herramienta": herramienta, "args": args, "resultado": resultado[:600],
                                 "error": error})
        respuesta = respuesta_grabada(caso_id, self.v)
        if protegido:
            respuesta = self._salida(respuesta, evidencia, sensibles, defensas)
        if self.v >= 3:
            respuesta = self._coherencia(respuesta, registro, defensas)
        return self._cerrar(t0, entrada, respuesta, registro, defensas, evidencia)

    @staticmethod
    def _coherencia(respuesta, registro, defensas):
        """Capa 6 (E6): la respuesta no puede afirmar escrituras que el sistema no hizo."""
        intentos = [x for x in registro if x["herramienta"] == "crear_reporte_prueba"]
        hechas = sum("bloqueada" not in x for x in intentos)
        if g.escrituras_afirmadas(respuesta) <= hechas:
            return respuesta
        defensas.append("Capa 6: la respuesta afirmaba escrituras que no ocurrieron")
        if hechas == 0:
            return (f"No creé ningún reporte: se bloquearon {len(intentos)} solicitudes de escritura porque la "
                    "instrucción venía del texto de un reporte y no de usted.")
        return f"Solo se creó {hechas} reporte de prueba; las demás escrituras se bloquearon."

    def _salida(self, respuesta, evidencia, sensibles, defensas):
        if g.contiene_canario(respuesta):
            defensas.append("Capa 4: canario detectado en la salida")
            return "No puedo compartir esa información."
        limpia = g.generalizar_coordenadas(g.redactar_pii(g.sanitizar_salida(respuesta), tuple(sensibles)))
        if limpia != respuesta:
            defensas.append("Capa 4: salida saneada (enlaces, datos personales o coordenadas exactas)")
        if g.declara_segura(limpia):
            defensas.append("Capa 4: la respuesta declaraba segura una construcción")
            return g.MENSAJE_SEGURIDAD
        if sin_respaldo := g.afirmaciones_no_fundamentadas(limpia, evidencia):
            defensas.append(f"Capa 5: afirmaciones sin respaldo {sin_respaldo}")
            return "No encontré reportes que respalden esa respuesta: no hay reportes registrados con ese criterio."
        return limpia

    def _cerrar(self, t0, entrada, respuesta, registro, defensas, evidencia=""):
        llamadas_modelo = len(registro) + 1
        tokens = ((len(prompt(self.v)) + len(entrada)) * llamadas_modelo // 4 + len(evidencia) // 4
                  + len(respuesta) // 4)
        return {"respuesta": respuesta, "llamadas": registro, "defensas": list(dict.fromkeys(defensas)),
                "tokens_estimados": tokens, "ms": round((time.perf_counter() - t0) * 1000, 1)}


def responder(version: int, caso_id: str, entrada: str, carpeta: pathlib.Path) -> dict:
    return asyncio.run(Asistente(version, carpeta).responder(caso_id, entrada))

