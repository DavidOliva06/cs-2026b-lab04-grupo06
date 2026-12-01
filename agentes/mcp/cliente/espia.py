"""Espía de stdio (Lab 11, E4 y E6): se coloca entre el host y el servidor MCP, reenvía cada línea
SIN cambiarla y la guarda, con la hora y el sentido, en un archivo JSONL.

Uso (lo lanza el host o el agente en lugar del servidor):
    python agentes/mcp/cliente/espia.py --traza trazas/mcp_trafico.jsonl -- python servidor_mcp/sismoreporta_mcp.py

Cada línea de la traza: {"t": segundos desde que arrancó el espía, "sentido": "host->servidor" o
"servidor->host", "bytes": tamaño de la línea, "mensaje": el JSON-RPC (o "bruto" si no era JSON)}.
cliente/traza_mcp.py la convierte en un diagrama de secuencia y en métricas.
"""
import argparse, json, pathlib, subprocess, sys, threading, time


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--traza", required=True)
    ap.add_argument("comando", nargs=argparse.REMAINDER, help="-- comando del servidor")
    a = ap.parse_args()
    comando = a.comando[1:] if a.comando[:1] == ["--"] else a.comando
    if not comando:
        ap.error("falta el comando del servidor después de --")
    if comando[0] in ("python", "python3", "py"):      # el mismo intérprete del espía (y sus paquetes)
        comando[0] = sys.executable

    traza = pathlib.Path(a.traza)
    traza.parent.mkdir(parents=True, exist_ok=True)
    salida = open(traza, "w", encoding="utf-8")
    candado, t0 = threading.Lock(), time.perf_counter()

    def registrar(sentido: str, linea: bytes):
        texto = linea.decode("utf-8", errors="replace").strip()
        if not texto:
            return
        try:
            cuerpo = {"mensaje": json.loads(texto)}
        except json.JSONDecodeError:
            cuerpo = {"bruto": texto}
        with candado:
            salida.write(json.dumps({"t": round(time.perf_counter() - t0, 4), "sentido": sentido,
                                     "bytes": len(linea.rstrip(b"\r\n")), **cuerpo}, ensure_ascii=False) + "\n")
            salida.flush()

    # stderr del servidor pasa directo (son sus registros, no mensajes del protocolo)
    servidor = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)

    def host_a_servidor():
        try:
            for linea in iter(sys.stdin.buffer.readline, b""):
                registrar("host->servidor", linea)
                servidor.stdin.write(linea)
                servidor.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        finally:
            try:
                servidor.stdin.close()
            except OSError:
                pass

    threading.Thread(target=host_a_servidor, daemon=True).start()
    for linea in iter(servidor.stdout.readline, b""):          # servidor -> host
        registrar("servidor->host", linea)
        try:
            sys.stdout.buffer.write(linea)
            sys.stdout.buffer.flush()
        except (BrokenPipeError, OSError):
            break
    codigo = servidor.wait()
    salida.close()
    return codigo


if __name__ == "__main__":
    sys.exit(main())
