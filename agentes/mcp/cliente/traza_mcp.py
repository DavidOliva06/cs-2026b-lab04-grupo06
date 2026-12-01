"""La secuencia se documenta sola (Lab 11, E6): convierte el tráfico JSON-RPC que guardó el espía
en un diagrama de secuencia Mermaid y en métricas del protocolo.

Uso:  python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/consulta/mcp_trafico.jsonl
Genera, junto a la traza: secuencia.mmd (y secuencia.png si mmdc está instalado), metricas.json y
metricas.md con mensajes, bytes, latencia por método, errores y el costo de contexto del catálogo.

Tokens: se estiman como caracteres / 4 (aproximación habitual; el valor exacto depende del
tokenizador de cada modelo). Lo que importa para E6 es la comparación entre catálogos.
"""
import collections, json, pathlib, shutil, subprocess, sys

CARACTERES_POR_TOKEN = 4


def cargar(archivo) -> list[dict]:
    return [json.loads(l) for l in open(archivo, encoding="utf-8") if l.strip()]


def tokens(texto: str) -> int:
    return round(len(texto) / CARACTERES_POR_TOKEN)


def _corto(s, n=38) -> str:
    s = " ".join(str(s).split()).replace(";", ",").replace("#", "N.").replace('"', "'")
    return s if len(s) <= n else s[:n] + "…"


def emparejar(eventos):
    """Une cada petición con su respuesta por id. Devuelve (llamadas, notificaciones)."""
    pendientes, llamadas, notificaciones = {}, [], []
    for e in eventos:
        m = e.get("mensaje", {})
        if "method" in m and "id" in m:
            pendientes[m["id"]] = e
        elif "method" in m:
            notificaciones.append(e)
        elif "id" in m and m["id"] in pendientes:
            p = pendientes.pop(m["id"])
            llamadas.append({"peticion": p, "respuesta": e, "metodo": p["mensaje"]["method"],
                             "ms": round((e["t"] - p["t"]) * 1000, 1)})
    return llamadas, notificaciones


def detalle_peticion(m) -> str:
    p = m.get("params", {})
    if m["method"] == "tools/call":
        args = ", ".join(f"{k}={_corto(v, 14)}" for k, v in p.get("arguments", {}).items())
        return f"tools/call {p.get('name')}({_corto(args, 60)})"
    if m["method"] in ("resources/read",):
        return f"resources/read {p.get('uri')}"
    if m["method"] == "prompts/get":
        return f"prompts/get {p.get('name')}"
    return m["method"]


def detalle_respuesta(m, metodo) -> tuple[str, bool]:
    if "error" in m:
        return f"ERROR JSON-RPC {m['error'].get('code')}: {_corto(m['error'].get('message'))}", True
    r = m.get("result", {})
    if metodo == "tools/list":
        return f"{len(r.get('tools', []))} herramientas", False
    if metodo == "server/discover":
        nombre = r.get("_meta", {}).get("io.modelcontextprotocol/serverInfo", {}).get("name") \
            or r.get("serverInfo", {}).get("name", "?")
        return f"servidor {nombre}, versión {', '.join(r.get('supportedVersions', []))}", False
    if metodo == "tools/call":
        texto = " ".join(c.get("text", "") for c in r.get("content", []))
        if r.get("isError"):
            return f"isError: {_corto(texto.split(': ', 1)[-1], 42)}", True
        if "structuredContent" in r:
            return "structuredContent: " + resumen_estructurado(r["structuredContent"]), False
        return _corto(texto, 40), False
    if metodo == "resources/read":
        return _corto(" ".join(c.get("text", "")[:60].lstrip("# ") for c in r.get("contents", [])), 34), False
    return "OK", False


def resumen_estructurado(sc) -> str:
    if "zonas" in sc:
        return _corto(", ".join(f"{z['zona']} {z['puntaje']}" for z in sc["zonas"]), 40) + \
            (" (con pruebas)" if sc.get("incluye_pruebas") else "")
    if isinstance(sc.get("result"), list):
        return f"{len(sc['result'])} reporte(s): " + _corto(", ".join(str(x.get("id")) for x in sc["result"]), 30)
    if "id" in sc:
        return f"creado {sc['id']}"
    return _corto(sc.get("result", sc), 40)


def aprobaciones(carpeta: pathlib.Path) -> list[tuple[str, str]]:
    """(herramienta, respuesta) de cada aprobación humana, en orden, según la traza del agente (si existe).
    La aprobación ocurre en el host y no viaja por el protocolo: se agrega como nota al diagrama."""
    archivo = carpeta / "agente.jsonl"
    if not archivo.exists():
        return []
    eventos = cargar(archivo)
    accion = {e["paso"]: e.get("accion") for e in eventos if e.get("tipo") == "accion"}
    return [(accion.get(e["paso"], "?"), e["respuesta"]) for e in eventos if e.get("tipo") == "aprobacion"]


SUSCRIPCION = "subscriptions/listen"   # 2026-07-28: queda abierta toda la sesión; su respuesta llega al cerrar


def cliente(eventos) -> str:
    """Nombre del host según el clientInfo que viaja en _meta (o en initialize, con el ciclo antiguo)."""
    for e in eventos:
        p = e.get("mensaje", {}).get("params", {})
        info = p.get("_meta", {}).get("io.modelcontextprotocol/clientInfo") or p.get("clientInfo")
        if info:
            return f"{info.get('title') or info.get('name')} {info.get('version', '')}".strip()
    return "host"


def diagrama(llamadas, notificaciones, humanas=(), host="Agente del Lab 10") -> str:
    humanas = list(humanas)
    lineas = ["sequenceDiagram", "    autonumber"] + (["    actor U as Humano"] if humanas else []) + [
              f"    participant H as {host} (host + cliente MCP)",
              "    participant S as Servidor sismoreporta (stdio)"]
    for c in sorted(llamadas + [{"notif": n} for n in notificaciones],
                    key=lambda c: c["peticion"]["t"] if "peticion" in c else c["notif"]["t"]):
        if "notif" in c:
            n = c["notif"]
            flecha = "H-)S" if n["sentido"] == "host->servidor" else "S-)H"
            lineas.append(f"    {flecha}: {n['mensaje']['method']}")
            continue
        if c["metodo"] == SUSCRIPCION:
            lineas.append(f"    H->>S: {SUSCRIPCION} (cambios de herramientas, prompts y recursos)")
            lineas.append("    Note over H,S: la suscripción queda abierta hasta cerrar la sesión")
            continue
        nombre = c["peticion"]["mensaje"].get("params", {}).get("name")
        while humanas and c["metodo"] == "tools/call":
            herramienta, respuesta = humanas[0]
            if respuesta == "n":                       # rechazada: nunca llega al servidor
                lineas.append(f"    Note over U,H: humano RECHAZA {herramienta}: no se envía")
                humanas.pop(0)
                continue
            if herramienta == nombre:
                lineas.append(f"    Note over U,H: humano aprueba {herramienta} (s)")
                humanas.pop(0)
            break
        lineas.append(f"    H->>S: {_corto(detalle_peticion(c['peticion']['mensaje']), 70)}")
        texto, error = detalle_respuesta(c["respuesta"]["mensaje"], c["metodo"])
        lineas.append(f"    S-->>H: {texto} ({c['ms']} ms)")
        if error:
            lineas.append("    Note over H,S: error de herramienta (isError): llega al modelo como resultado")
    return "\n".join(lineas) + "\n"


def visible_al_modelo(t: dict) -> str:
    """Lo que un host entrega al modelo como definición de cada herramienta: nombre, descripción y
    esquema de entrada. El outputSchema y las anotaciones los usa el host, no el modelo."""
    return json.dumps({k: t[k] for k in ("name", "description", "inputSchema") if k in t}, ensure_ascii=False)


def costo_catalogo(llamadas) -> dict:
    lista = next((c for c in llamadas if c["metodo"] == "tools/list"), None)
    if not lista:
        return {}
    tools = lista["respuesta"]["mensaje"]["result"]["tools"]
    por_herramienta = {t["name"]: {"caracteres": len(json.dumps(t, ensure_ascii=False)),
                                   "tokens_modelo": tokens(visible_al_modelo(t)),
                                   "descripcion_tokens": tokens(t.get("description", ""))} for t in tools}
    total = json.dumps(tools, ensure_ascii=False)
    modelo = "".join(visible_al_modelo(t) for t in tools)
    return {"herramientas": len(tools), "caracteres": len(total), "tokens": tokens(total),
            "caracteres_modelo": len(modelo), "tokens_modelo": tokens(modelo), "por_herramienta": por_herramienta}


def metricas(eventos, llamadas) -> dict:
    por_metodo = collections.defaultdict(list)
    for c in llamadas:
        if c["metodo"] != SUSCRIPCION:          # su "latencia" es la duración de la sesión
            por_metodo[c["metodo"]].append(c["ms"])
    errores_herramienta = sum(1 for c in llamadas if c["metodo"] == "tools/call"
                              and c["respuesta"]["mensaje"].get("result", {}).get("isError"))
    errores_rpc = sum(1 for c in llamadas if "error" in c["respuesta"]["mensaje"] and c["metodo"] != SUSCRIPCION)
    return {
        "mensajes": len(eventos),
        "bytes": sum(e["bytes"] for e in eventos),
        "bytes_host_a_servidor": sum(e["bytes"] for e in eventos if e["sentido"] == "host->servidor"),
        "bytes_servidor_a_host": sum(e["bytes"] for e in eventos if e["sentido"] == "servidor->host"),
        "duracion_s": round(eventos[-1]["t"] - eventos[0]["t"], 3) if eventos else 0,
        "latencia_ms": {m: {"llamadas": len(v), "promedio": round(sum(v) / len(v), 1), "max": max(v)}
                        for m, v in por_metodo.items()},
        "herramientas_llamadas": dict(collections.Counter(c["peticion"]["mensaje"]["params"]["name"]
                                                          for c in llamadas if c["metodo"] == "tools/call")),
        "errores_de_herramienta": errores_herramienta,
        "errores_json_rpc": errores_rpc,
        "host": cliente(eventos),
        "suscripciones": sum(1 for c in llamadas if c["metodo"] == SUSCRIPCION),
        "catalogo": costo_catalogo(llamadas),
    }


def tabla(m: dict) -> str:
    filas = [f"- Host: {m['host']}.", f"- Mensajes JSON-RPC: **{m['mensajes']}** ({m['bytes']} bytes: {m['bytes_host_a_servidor']} del host "
             f"y {m['bytes_servidor_a_host']} del servidor), en {m['duracion_s']} s de conexión.",
             f"- Errores: {m['errores_de_herramienta']} de herramienta (isError) y {m['errores_json_rpc']} de JSON-RPC.",
             "", "| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |", "|---|---|---|---|"]
    filas += [f"| {k} | {v['llamadas']} | {v['promedio']} | {v['max']} |" for k, v in m["latencia_ms"].items()]
    cat = m["catalogo"]
    if cat:
        filas += ["", f"Catálogo: {cat['herramientas']} herramientas. La respuesta de `tools/list` ocupa "
                      f"{cat['caracteres']} caracteres (≈ {cat['tokens']} tokens); lo que el host entrega al modelo "
                      f"(nombre, descripción e inputSchema) ocupa {cat['caracteres_modelo']} caracteres, "
                      f"**≈ {cat['tokens_modelo']} tokens en cada llamada al modelo**.", "",
                  "| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |",
                  "|---|---|---|---|"]
        filas += [f"| {n} | {v['caracteres']} | {v['tokens_modelo']} | {v['descripcion_tokens']} |"
                  for n, v in cat["por_herramienta"].items()]
    return "\n".join(filas) + "\n"


def main(archivo):
    archivo = pathlib.Path(archivo)
    eventos = cargar(archivo)
    llamadas, notificaciones = emparejar(eventos)
    carpeta = archivo.parent
    host = cliente(eventos)
    host = "Agente del Lab 10" if host.startswith("agente-lab10") else host
    (carpeta / "secuencia.mmd").write_text(diagrama(llamadas, notificaciones, aprobaciones(carpeta), host),
                                           encoding="utf-8")
    m = metricas(eventos, llamadas)
    (carpeta / "metricas.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    (carpeta / "metricas.md").write_text(tabla(m), encoding="utf-8")
    if shutil.which("mmdc"):
        subprocess.run(["mmdc", "-i", str(carpeta / "secuencia.mmd"), "-o", str(carpeta / "secuencia.png"),
                        "-w", "1400", "-b", "white"], capture_output=True)
    print(tabla(m))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "agentes/mcp/trazas/consulta/mcp_trafico.jsonl")
