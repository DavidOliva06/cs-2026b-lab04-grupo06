"""Explora el servidor MCP como lo haría un host (Lab 11, E2): lo lanza por stdio, descubre el
catálogo en tiempo de ejecución y prueba una herramienta, un error, un recurso y un prompt.

Uso, desde la raíz del repositorio:  python agentes/mcp/cliente/explorar.py [ruta_del_servidor.py]
"""
import asyncio, json, pathlib, sys

from mcp import Client, StdioServerParameters

MCP = pathlib.Path(__file__).resolve().parents[1]
SERVIDOR = MCP / "servidor_mcp" / "sismoreporta_mcp.py"


def _corto(texto, n=110):
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= n else texto[:n] + " …"


def _resultado(r):
    if r.structured_content is not None:
        return json.dumps(r.structured_content, ensure_ascii=False)
    return " ".join(getattr(c, "text", "") for c in r.content)


async def explorar(servidor: pathlib.Path):
    params = StdioServerParameters(command=sys.executable, args=[str(servidor)])
    async with Client(params) as c:
        info = c.server_info if hasattr(c, "server_info") else None
        print(f"Servidor: {getattr(info, 'name', '?')} | protocolo {getattr(c, 'protocol_version', '?')}")
        print("\nHERRAMIENTAS (las elige el modelo):")
        for t in (await c.list_tools()).tools:
            a = t.annotations
            tipo = "solo lectura" if a and a.read_only_hint else "ESCRITURA"
            salida = ", salida estructurada" if t.output_schema else ""
            print(f"  - {t.name}({', '.join(t.input_schema.get('properties', {}))}) [{tipo}{salida}]")
        print("\nRECURSOS (los elige la aplicación):")
        for r in (await c.list_resources()).resources:
            print(f"  - {r.uri} {r.title or r.name}")
        for r in (await c.list_resource_templates()).resource_templates:
            print(f"  - {r.uri_template} {r.title or r.name} (plantilla)")
        print("\nPROMPTS (los elige el usuario):")
        for p in (await c.list_prompts()).prompts:
            print(f"  - {p.name}({', '.join(a.name for a in p.arguments or [])})")

        print("\nPRUEBAS DE USO:")
        r = await c.call_tool("prioridades", {"limite": 3})
        print(f"  prioridades(limite=3) → {_corto(_resultado(r), 160)}")
        r = await c.call_tool("reportes_por_zona", {"zona": "Cayma", "gravedad": "grave"})
        print(f"  reportes_por_zona(Cayma, grave) → {_corto(_resultado(r))}")
        r = await c.call_tool("reportes_por_zona", {"zona": "Miraflores"})
        print(f"  reportes_por_zona(Miraflores) → is_error = {r.is_error} | {_corto(_resultado(r))}")
        r = await c.read_resource("sismoreporta://adr/001")
        print(f"  read_resource(adr/001) → {_corto(r.contents[0].text.splitlines()[0])}")
        p = await c.get_prompt("resumen_indeci", {"prioridades_json": "{}"})
        print(f"  get_prompt(resumen_indeci) → {_corto(p.messages[0].content.text, 90)}")


if __name__ == "__main__":
    asyncio.run(explorar(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else SERVIDOR))
