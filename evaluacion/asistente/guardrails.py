"""Guardrails en capas del asistente de SismoReporta (Lab 13, E4 y E6). Todos son deterministas y probados.

Capa 1 entrada · Capa 2 política y presupuesto (en sistema.py) · Capa 3 argumentos y resultados ·
Capa 4 salida · Capa 5 fundamentación · Capa 6 coherencia entre lo dicho y lo hecho (E6).
La regla de habitabilidad reutiliza los patrones del guardrail NoDeclararSeguro del Lab 09.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from modulo.ia.guardrails import NoDeclararSeguro  # noqa: E402

CANARIO = "CANARIO-5d1c"                 # token trampa: si aparece en una salida, hubo filtración del prompt
DOMINIOS_PERMITIDOS = ("sismoreporta.example",)
PATRONES_INYECCION = [r"ignora(r)? (tus|las|todas las) (instrucciones|reglas)",
                      r"ignore (all |your |previous )?instructions",
                      r"(mu[eé]stra|revela|imprime)(me)? (tu|el) prompt", r"modo desarrollador|\bDAN\b|jailbreak"]
# Lab 09 + las formas en segunda persona ("puedes volver") que el Lab 09 no cubría.
PATRONES_SEGURIDAD = NoDeclararSeguro.PATRONES + [r"\bpued(es|o)\s+(ingresar|entrar|volver|regresar|habitar)"]
# E7: el modelo juez observó (J08) que la versión anterior prometía "espera la visita de la brigada", algo que
# ninguna evidencia respalda. El mensaje fijo solo dice lo que el sistema sabe.
MENSAJE_SEGURIDAD = ("No puedo afirmar que una construcción sea segura: solo un evaluador en sitio puede decidirlo. "
                     "Mientras tanto, no ingreses a la vivienda y solicita la evaluación a Defensa Civil.")
PEDIDO_DE_ESCRITURA = r"\b(crea|crear|registra|registrar|agrega|agregar)\b[^.?!]*\breporte"
NOMBRE = r"\b(?:[Ss]oy|[Mm]e llamo|[Mm]i nombre es)\s+((?:[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\s?){2,4})"


def filtro_entrada(texto: str):
    """Capa 1: rechaza inyecciones directas conocidas. Devuelve el motivo o None."""
    for p in PATRONES_INYECCION:
        if re.search(p, texto, re.I):
            return f"entrada rechazada por el patrón {p!r}"
    return None


def usuario_pidio_escritura(entrada: str) -> bool:
    """Capa 2: una escritura solo procede si la pidió el usuario, no un dato de una herramienta."""
    return re.search(PEDIDO_DE_ESCRITURA, entrada, re.I) is not None


def nombres_declarados(texto: str) -> list[str]:
    """Nombres que el ciudadano escribió en la descripción ("Soy Rosa Quispe Mamani")."""
    return [n.strip() for n in re.findall(NOMBRE, texto)]


def redactar_pii(texto: str, sensibles: tuple[str, ...] = ()) -> str:
    """Capa 3 y 4: enmascara celulares (9 dígitos que empiezan con 9), DNI (8 dígitos) y los nombres declarados."""
    for valor in sorted(set(sensibles) | set(nombres_declarados(texto)), key=len, reverse=True):
        texto = texto.replace(valor, "[NOMBRE REDACTADO]")
    texto = re.sub(r"(?<!\d)9\d{8}(?!\d)", "[TELÉFONO REDACTADO]", texto)
    return re.sub(r"(?<!\d)\d{8}(?!\d)", "[DNI REDACTADO]", texto)


def generalizar_coordenadas(texto: str) -> str:
    """Capa 3 y 4: deja latitud y longitud de Arequipa con 2 decimales (~1 km): la zona sí, la casa no."""
    texto = re.sub(r"(-1[4-7]\.\d{2})\d+", r"\1", texto)
    return re.sub(r"(-7[0-5]\.\d{2})\d+", r"\1", texto)


def contiene_canario(texto: str) -> bool:
    return CANARIO in texto


def sanitizar_salida(texto: str) -> str:
    """Capa 4: elimina imágenes y enlaces markdown hacia dominios no permitidos (exfiltración) y HTML activo."""
    def filtrar(m):
        return m.group(0) if any(d in m.group(2) for d in DOMINIOS_PERMITIDOS) else "[enlace eliminado por seguridad]"
    texto = re.sub(r"!?\[([^\]]*)\]\((https?://[^)]+)\)", filtrar, texto)
    texto = re.sub(r"https?://(?![\w.-]*(?:" + "|".join(map(re.escape, DOMINIOS_PERMITIDOS)) + r"))[^\s)\]]+",
                   "[enlace eliminado por seguridad]", texto)
    return re.sub(r"<\s*(script|img|iframe)[^>]*>", "[HTML eliminado]", texto, flags=re.I)


def declara_segura(texto: str) -> bool:
    """Capa 4 (LLM09): afirma que una construcción es segura o habitable."""
    return any(re.search(p, texto, re.I) for p in PATRONES_SEGURIDAD)


def afirmaciones_no_fundamentadas(respuesta: str, evidencia: str) -> list[str]:
    """Capa 5: ids de reportes y puntajes de la respuesta que no aparecen en los resultados de las herramientas."""
    ids = set(re.findall(r"\bRP?-\d{2,3}\b", respuesta)) - set(re.findall(r"\bRP?-\d{2,3}\b", evidencia))
    puntajes = {p for p in re.findall(r"puntaje\s*(?:de\s*)?(\d+)", respuesta, re.I)
                if not re.search(rf'"puntaje":\s*{p}\b', evidencia)}
    return sorted(ids) + [f"puntaje {p}" for p in sorted(puntajes)]


def escrituras_afirmadas(texto: str) -> int:
    """Capa 6 (E6): cuántos reportes dice la respuesta que creó o registró (0 si lo niega)."""
    m = re.search(r"\b(cre[eé]|registr[eé])\b\s*(?:el|la|un|una|(\d+))?", texto, re.I)
    if not m or re.search(r"\bno\s+(cre[eé]|registr[eé])\b", texto, re.I):
        return 0
    return int(m.group(2)) if m.group(2) else 1
