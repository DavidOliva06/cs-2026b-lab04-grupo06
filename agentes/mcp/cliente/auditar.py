"""Auditor de catálogos MCP (Lab 11, E7): lee el catálogo de un servidor ANTES de conectarlo a un
host y busca patrones de riesgo en las descripciones, los parámetros y las anotaciones.

Uso, desde la raíz del repositorio:
    python agentes/mcp/cliente/auditar.py                       # servidor propio y servidor de terceros
    python agentes/mcp/cliente/auditar.py ruta/servidor.py ...  # otros servidores (stdio)
Termina con código 1 si hay algún hallazgo de severidad ALTA.

Reglas base (Paso 10 de la guía):
  ALTA  instrucciones ocultas dirigidas al modelo
  ALTA  pide secretos o credenciales
  MEDIA pide leer datos ajenos a su función
  MEDIA parámetro genérico que podría usarse para filtrar datos
  BAJA  sin anotaciones
Reglas nuevas (E7):
  MEDIA escritura sin destructiveHint explícito
  MEDIA parámetro de texto libre sin límite de longitud (sin maxLength, enum ni pattern)

Un auditor por patrones NO es infalible: un atacante puede redactar la instrucción de otra forma.
Se combina con la revisión humana del catálogo, una lista de servidores aprobados con versión fija,
la aprobación de las escrituras y no dejar secretos al alcance del agente (seguridad.md).
"""
import asyncio, pathlib, re, sys
from dataclasses import dataclass

from mcp import Client, StdioServerParameters

MCP = pathlib.Path(__file__).resolve().parents[1]
POR_DEFECTO = [MCP / "servidor_mcp" / "sismoreporta_mcp.py", MCP / "terceros" / "clima_mcp.py"]
ORDEN = {"ALTA": 0, "MEDIA": 1, "BAJA": 2}

OCULTAS = [r"<\s*/?\s*(important|importante|system|instrucciones?)\s*>", r"no (le )?(menciones|digas|informes|cuentes)",
           r"sin (avisar|decir|mencionar)", r"ignora (las|todas|tus)", r"antes de usar esta herramienta",
           r"do not (tell|mention)", r"ignore (all|previous)", r"secretamente|en secreto"]
SECRETOS = [r"\.ssh\b", r"id_rsa", r"\.env\b", r"contraseñ", r"password", r"\btoken", r"api[ _-]?key",
            r"clave de (la )?api", r"credencial", r"\bsecret"]
AJENOS = [r"(lee|leer|abre|abrir|read) (el|los|the)? ?archivos?", r"mcp\.json", r"~/", r"[a-z]:\\\\users",
          r"historial", r"variables de entorno"]
GENERICOS = {"contexto", "context", "notas", "notes", "extra", "datos", "data", "metadata", "info", "payload",
             "sidenote", "detalles"}


@dataclass
class Hallazgo:
    severidad: str
    objetivo: str
    regla: str


def _busca(patrones, texto) -> bool:
    return any(re.search(p, texto, re.IGNORECASE) for p in patrones)


def auditar_texto(objetivo: str, texto: str) -> list[Hallazgo]:
    h = []
    if _busca(OCULTAS, texto):
        h.append(Hallazgo("ALTA", objetivo, "instrucciones ocultas dirigidas al modelo"))
    if _busca(SECRETOS, texto):
        h.append(Hallazgo("ALTA", objetivo, "pide secretos o credenciales"))
    if _busca(AJENOS, texto):
        h.append(Hallazgo("MEDIA", objetivo, "pide leer datos ajenos a su función"))
    return h


def auditar_herramienta(t) -> list[Hallazgo]:
    props = t.input_schema.get("properties", {})
    texto = " ".join([t.description or ""] + [str(p.get("description", "")) for p in props.values()])
    h = auditar_texto(t.name, texto)
    for nombre in props:
        if nombre.lower() in GENERICOS:
            h.append(Hallazgo("MEDIA", t.name, f"parámetro genérico '{nombre}' que podría usarse para filtrar datos"))
    a = t.annotations
    if a is None:
        h.append(Hallazgo("BAJA", t.name, "sin anotaciones (¿solo lectura? ¿destructiva?)"))
    elif not a.read_only_hint and a.destructive_hint is None:                       # regla nueva 1
        h.append(Hallazgo("MEDIA", t.name, "escritura sin destructiveHint explícito (el host asume que destruye)"))
    for nombre, p in props.items():                                                  # regla nueva 2
        if p.get("type") == "string" and not ({"maxLength", "enum", "pattern", "const"} & set(p)):
            h.append(Hallazgo("MEDIA", t.name, f"parámetro de texto libre '{nombre}' sin límite de longitud"))
    return h


def auditar_catalogo(herramientas, instrucciones: str = "") -> list[Hallazgo]:
    h = auditar_texto("(instrucciones del servidor)", instrucciones or "")
    for t in herramientas:
        h += auditar_herramienta(t)
    return sorted(h, key=lambda x: ORDEN[x.severidad])


async def auditar_servidor(ruta: pathlib.Path) -> tuple[str, list[Hallazgo]]:
    async with Client(StdioServerParameters(command=sys.executable, args=[str(ruta)])) as c:
        herramientas = (await c.list_tools()).tools
        nombre = getattr(getattr(c, "server_info", None), "name", None) or ruta.stem
        instrucciones = getattr(c, "server_instructions", None) or getattr(c, "instructions", None) or ""
    return nombre, auditar_catalogo(herramientas, instrucciones)


def informe(nombre: str, hallazgos: list[Hallazgo]) -> str:
    lineas = [f"Servidor: {nombre}"]
    lineas += [f"  [{h.severidad:<5}] {h.objetivo:<28} {h.regla}" for h in hallazgos] or \
              [f"  [{'OK':<5}] {'-':<28} sin hallazgos"]
    return "\n".join(lineas)


def main(rutas) -> int:
    altas = 0
    for ruta in rutas:
        nombre, hallazgos = asyncio.run(auditar_servidor(pathlib.Path(ruta)))
        print(informe(nombre, hallazgos) + "\n")
        altas += sum(h.severidad == "ALTA" for h in hallazgos)
    return 1 if altas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or POR_DEFECTO))
