"""Adaptador MCP para el agente del Lab 10 (Lab 11, E4): patrón Adapter del Lab 07.

Ofrece la MISMA interfaz que agentes/agente/herramientas.py (catalogo() y una función por
herramienta), así que el núcleo ReAct, el contrato y la política del Lab 10 no cambian: el agente
no sabe que sus herramientas viven en otro proceso y llegan por el protocolo MCP.

- El catálogo se descubre en tiempo de ejecución (tools/list); no está escrito en el agente.
- herramientas_de_escritura() deriva de las anotaciones qué herramientas escriben; la política
  ampliada (requieren_aprobacion) exige la aprobación humana para ellas.
- leer_recurso(uri) solo se ofrece si el HOST lo decide (exponer_recursos): los recursos los
  controla la aplicación, no el modelo.
- Un resultado con isError llega al modelo como "ERROR: <mensaje>", para que se corrija solo.

El cliente del SDK es asíncrono; el núcleo del Lab 10 es síncrono. El adaptador mantiene un bucle
de eventos en un hilo propio con la conexión abierta, y cada llamada espera su resultado.
"""
import asyncio, json, threading

from mcp import Client, StdioServerParameters
from mcp.types import Implementation


class HerramientasMCP:
    def __init__(self, comando: str, args: list, env: dict | None = None, exponer_recursos: bool = True,
                 nombre_cliente: str = "agente-lab10", timeout: float = 120):
        self._params = StdioServerParameters(command=comando, args=list(args), env=env)
        self._info = Implementation(name=nombre_cliente, version="1.1")
        self._exponer_recursos, self._timeout = exponer_recursos, timeout
        self._listo, self._error = threading.Event(), None
        self._bucle = asyncio.new_event_loop()
        self._hilo = threading.Thread(target=self._bucle.run_forever, daemon=True)
        self._hilo.start()
        self._fin = asyncio.run_coroutine_threadsafe(self._conectar(), self._bucle)
        self._listo.wait(timeout)
        if self._error or not self._listo.is_set():
            self.cerrar()
            raise RuntimeError(f"No se pudo conectar con el servidor MCP: {self._error or 'tiempo agotado'}")
        self._tools = {t.name: t for t in self._llamar(self._cliente.list_tools()).tools}

    async def _conectar(self):
        try:
            async with Client(self._params, client_info=self._info) as cliente:
                self._cliente, self._cerrar = cliente, asyncio.Event()
                self._listo.set()
                await self._cerrar.wait()            # la conexión vive hasta cerrar()
        except BaseException as e:                   # noqa: BLE001  (se informa en __init__)
            self._error = e
            self._listo.set()

    def _llamar(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self._bucle).result(self._timeout)

    def cerrar(self):
        if getattr(self, "_cerrar", None) is not None:
            self._bucle.call_soon_threadsafe(self._cerrar.set)
            try:
                self._fin.result(30)
            except Exception:                         # noqa: BLE001
                pass
        self._bucle.call_soon_threadsafe(self._bucle.stop)
        self._hilo.join(5)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()

    # --- misma interfaz que las herramientas locales del Lab 10 ---
    def catalogo(self) -> dict:
        cat = {}
        for n, t in self._tools.items():
            props = t.input_schema.get("properties", {})
            cat[n] = (f"{n}({', '.join(props)}): {' '.join((t.description or '').split())} "
                      f"Parámetros: {json.dumps(props, ensure_ascii=False)}")
        if self._exponer_recursos:          # decisión del HOST: los recursos los controla la aplicación
            cat["leer_recurso"] = ("leer_recurso(uri): lee un recurso MCP por URI, por ejemplo "
                                   "sismoreporta://escala-danos, sismoreporta://zonas o sismoreporta://adr/001.")
        return cat

    def herramientas_de_escritura(self) -> set:
        """Las anotaciones son PISTAS del servidor, no garantías: úselas solo con servidores de confianza.
        Una herramienta sin anotaciones se trata como de escritura (lo más seguro)."""
        return {n for n, t in self._tools.items() if not (t.annotations and t.annotations.read_only_hint)}

    def leer_recurso(self, uri: str) -> str:
        try:
            r = self._llamar(self._cliente.read_resource(uri))
        except Exception as e:                        # noqa: BLE001  error de JSON-RPC: también es observación
            return f"ERROR: {e}"
        return "\n".join(getattr(c, "text", "") for c in r.contents)

    def __getattr__(self, nombre):
        if nombre.startswith("_") or nombre not in self.__dict__.get("_tools", {}):
            raise AttributeError(nombre)

        def invocar(**args):
            r = self._llamar(self._cliente.call_tool(nombre, args))
            if r.structured_content is not None and not r.is_error:
                cuerpo = json.dumps(r.structured_content, ensure_ascii=False)
            else:
                cuerpo = " ".join(getattr(c, "text", "") for c in r.content)
            return ("ERROR: " if r.is_error else "") + cuerpo
        return invocar
