"""Tabla 9 de la guía (Lab 11, E6): el mismo servidor con un cliente actual (protocolo 2026-07-28,
sin sesión) y con uno antiguo (mode="legacy": initialize + notifications/initialized), ambos
detrás del espía para comparar los mensajes del inicio.

Uso:  python agentes/mcp/cliente/comparar_ciclo.py
Genera agentes/mcp/trazas/ciclo/{actual,legacy}/mcp_trafico.jsonl con la misma consulta.
"""
import asyncio, json, pathlib, sys

from mcp import Client, StdioServerParameters

MCP = pathlib.Path(__file__).resolve().parents[1]


async def consulta(modo: str):
    traza = MCP / "trazas" / "ciclo" / modo / "mcp_trafico.jsonl"
    params = StdioServerParameters(command=sys.executable, args=[
        str(MCP / "cliente" / "espia.py"), "--traza", str(traza), "--", sys.executable,
        str(MCP / "servidor_mcp" / "sismoreporta_mcp.py")])
    async with Client(params, mode="legacy" if modo == "legacy" else "auto") as c:
        await c.list_tools()
        await c.call_tool("prioridades", {"limite": 1})
    return traza


def metodos(traza) -> list[str]:
    salida = []
    for l in open(traza, encoding="utf-8"):
        m = json.loads(l)["mensaje"]
        if "method" in m:
            version = (m.get("params", {}).get("protocolVersion")
                       or m.get("params", {}).get("_meta", {}).get("io.modelcontextprotocol/protocolVersion"))
            salida.append(m["method"] + (f" ({version})" if version and m["method"] in ("initialize", "server/discover") else ""))
    return salida


if __name__ == "__main__":
    for modo in ("actual", "legacy"):
        traza = asyncio.run(consulta(modo))
        print(f"{modo:7}: {' → '.join(metodos(traza))}")
