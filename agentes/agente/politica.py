"""Guardrails: qué puede hacer el agente, cuántas veces y con qué aprobación.

Adaptación a SismoReporta (Lab 10, E2): la ruta protegida se compara ya normalizada, así que
"tests\\x.py", "./tests/x.py" o "src/../tests/x.py" también quedan bloqueadas.

Política ampliada (Lab 11, E4): requieren_aprobacion es el conjunto de herramientas que pasan por el
humano antes de ejecutarse. Con el servidor MCP se deriva de las anotaciones
(HerramientasMCP.herramientas_de_escritura()), así que crear_reporte_prueba pide aprobación sin
que la política conozca su nombre. editar_archivo sigue pidiendo aprobación como en el Lab 10.
"""
import posixpath, re
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class Decision:
    permitido: bool
    motivo: str = ""
    aprobacion: Optional[str] = None                # E6: "s" o "n" si la edición pasó por el humano


@dataclass
class Politica:
    herramientas_permitidas: set = field(default_factory=lambda: {
        "listar_archivos", "leer_archivo", "buscar", "ejecutar_pruebas", "editar_archivo", "ejecutar_comando"})
    comandos_permitidos: tuple = (r"^python -m pytest\b", r"^radon cc\b", r"^lint-imports\b", r"^git (status|diff)\b")
    rutas_protegidas: tuple = ("tests/",)          # el agente no puede "arreglar" las pruebas para que pasen
    max_pasos: int = 15
    # E6: en el original era un atributo de clase y no se podía pasar al crear la política.
    aprobar_edicion: Optional[Callable[[dict], bool]] = None   # humano en el circuito (human-in-the-loop)
    requieren_aprobacion: set = field(default_factory=set)      # Lab 11: herramientas que escriben (MCP)

    def evaluar(self, accion: str, args: dict, paso: int) -> Decision:
        if paso > self.max_pasos:
            return Decision(False, f"Se alcanzó el máximo de {self.max_pasos} pasos")
        if accion not in self.herramientas_permitidas:
            return Decision(False, f"Herramienta no permitida: {accion}")
        if accion == "ejecutar_comando":
            cmd = str(args.get("comando", ""))
            if re.search(r"[;&|`$<>\n\r]", cmd):          # E3: sin encadenar, redirigir ni sustituir comandos
                return Decision(False, f"Comando con operadores de shell no permitidos: {cmd!r}")
            if not any(re.search(p, cmd) for p in self.comandos_permitidos):
                return Decision(False, f"Comando fuera de la lista permitida: {cmd!r}")
        if accion == "editar_archivo":
            ruta = posixpath.normpath(str(args.get("ruta", "")).replace("\\", "/")).lstrip("/")
            if (ruta + "/").startswith(self.rutas_protegidas):
                return Decision(False, f"Ruta protegida: {ruta}")
            if self.aprobar_edicion:                                  # ESPERANDO_APROBACION
                return self._preguntar(args, "la edición")
        if accion in self.requieren_aprobacion:                       # Lab 11: escritura vía MCP
            if not self.aprobar_edicion:                              # sin humano no se escribe
                return Decision(False, f"{accion} escribe y requiere aprobación humana, pero no hay aprobador")
            return self._preguntar({"herramienta": accion, "args": args}, f"la llamada a {accion}")
        return Decision(True)

    def _preguntar(self, args: dict, que: str) -> Decision:
        if not self.aprobar_edicion(args):
            motivo = getattr(self.aprobar_edicion, "ultimo_motivo", "")
            return Decision(False, f"El revisor humano rechazó {que}" + (f". Motivo: {motivo}" if motivo else ""),
                            aprobacion="n")
        return Decision(True, aprobacion="s")
