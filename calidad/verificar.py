"""Compuertas de calidad para código asistido por IA (Lab 12): la IA propone, las compuertas verifican.

Adaptado del verificar.py del docente (AgroConecta) a SismoReporta:
- los módulos viven en src/ (paquete `modulo`) y src/modulo (`externos`), como en pytest.ini;
- las pruebas se eligen por argumento (por defecto, toda la carpeta tests/);
- cada herramienta se ejecuta con el mismo intérprete si no está en el PATH (lección del Lab 10 con lint-imports);
- el resultado queda en calidad/resultados/calidad_<modulo>.json.

Uso, desde la raíz del repositorio:
    python calidad/verificar.py modulo.priorizacion tests/test_issue_03.py
    python calidad/verificar.py modulo.priorizacion          # con toda la suite
Código de salida 1 si alguna compuerta falla (así la CI bloquea el Pull Request).
"""
import ast
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
RUTAS = [RAIZ / "src", RAIZ / "src" / "modulo", RAIZ]   # RAIZ: borrador_ia/ (E5)
APROBADAS = {linea.strip() for linea in open(RAIZ / "calidad" / "dependencias_aprobadas.txt", encoding="utf-8")
             if linea.strip() and not linea.startswith("#")}
UMBRAL_COBERTURA = 85
RANGOS = "ABCDEF"
RESULTADOS = RAIZ / "calidad" / "resultados"
ENTORNO = {**os.environ, "PYTHONPATH": os.pathsep.join(str(r) for r in RUTAS), "PYTHONUTF8": "1"}


def herramienta(nombre: str) -> list[str]:
    """El ejecutable si está en el PATH; si no, `python -m <nombre>` con este mismo intérprete."""
    return [shutil.which(nombre)] if shutil.which(nombre) else [sys.executable, "-m", nombre]


def correr(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env=ENTORNO, stdin=subprocess.DEVNULL)


def g_dependencias(archivo: pathlib.Path):
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    usados = set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Import):
            usados |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            usados.add(n.module.split(".")[0])
    malos = sorted(u for u in usados if u not in APROBADAS)
    return not malos, f"no aprobadas: {', '.join(malos)}" if malos else f"{len(usados)} importaciones aprobadas"


def g_pruebas(archivo: pathlib.Path, pruebas: list[str]):
    rel = archivo.relative_to(RAIZ)
    reporte = RESULTADOS / ".cov.json"
    r = correr([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", *pruebas,
                f"--cov={rel.parent}", f"--cov-report=json:{reporte}"])
    resumen = (r.stdout.strip().splitlines() or ["?"])[-1]
    pasadas = int(m.group(1)) if (m := re.search(r"(\d+) passed", resumen)) else 0
    fallidas = sum(int(x) for x in re.findall(r"(\d+) (?:failed|errors?)", resumen))
    cobertura = 0.0
    try:
        datos = json.loads(reporte.read_text(encoding="utf-8"))["files"]
        cobertura = next(v["summary"]["percent_covered"] for k, v in datos.items()
                         if pathlib.Path(k).as_posix().endswith(rel.as_posix()))
    except (OSError, KeyError, StopIteration, ValueError):
        pass
    detalle = f"{pasadas} pasan, {fallidas} fallan" + ("" if pasadas or fallidas else f" ({resumen[:60]})")
    return ((fallidas == 0 and pasadas > 0, detalle, pasadas),
            (cobertura >= UMBRAL_COBERTURA, f"{cobertura:.0f} % (mínimo {UMBRAL_COBERTURA} %)", cobertura))


def g_ruff(archivo: pathlib.Path, pruebas: list[str]):
    """Sobre el módulo y sobre los archivos de pruebas indicados (E4: un import duplicado en las pruebas de T-B
    pasó las 7 compuertas porque Ruff solo miraba el módulo)."""
    archivos = [str(archivo)] + [p for p in pruebas if p.endswith(".py") and (RAIZ / p).is_file()]
    r = correr([*herramienta("ruff"), "check", "--output-format=json", *archivos])
    hallazgos = json.loads(r.stdout or "[]")
    codigos = ", ".join(sorted({h["code"] for h in hallazgos}))
    return not hallazgos, f"{len(hallazgos)} hallazgo(s)" + (f": {codigos}" if codigos else ""), len(hallazgos)


def g_bandit(archivo: pathlib.Path):
    r = correr([*herramienta("bandit"), "-q", "-f", "json", str(archivo)])
    resultados = json.loads(r.stdout or "{}").get("results", [])
    detalle = ", ".join(sorted({f"{x['test_id']} ({x['issue_severity']})" for x in resultados}))
    return not resultados, (detalle or "sin hallazgos"), len(resultados)


def g_radon(archivo: pathlib.Path):
    r = correr([*herramienta("radon"), "cc", "-j", str(archivo)])
    bloques = next(iter(json.loads(r.stdout or "{}").values()), [])
    if isinstance(bloques, dict):          # radon informa un error de análisis como diccionario
        return False, f"error de radon: {bloques.get('error', '?')}", None
    peor = max((b["rank"] for b in bloques), default="A", key=RANGOS.index)
    cc = max((b["complexity"] for b in bloques), default=0)
    return RANGOS.index(peor) <= 1, f"máximo {peor} (CC={cc})", cc


def g_arquitectura():
    """Compuerta nueva (E5): los contratos de .importlinter (ADR-001, ADR-005 y HU-02) del Lab 08."""
    comando = (["lint-imports"] if shutil.which("lint-imports")
               else [sys.executable, "-c", "from importlinter.cli import lint_imports_command as l; l()"])
    r = correr([*comando, "--no-cache"])
    m = re.search(r"Contracts: (\d+) kept, (\d+) broken", r.stdout)
    if not m:
        return False, f"no se pudo ejecutar import-linter ({(r.stderr or r.stdout).strip()[-80:]})", None
    rotos = int(m.group(2))
    return rotos == 0, f"{m.group(1)} contratos cumplidos, {rotos} rotos", rotos


def g_secretos(archivo: pathlib.Path):
    texto = archivo.read_text(encoding="utf-8")
    hallados = re.findall(r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|(?i:api[_-]?key|password|token)\s*=\s*['\"][^'\"]+)",
                          texto)
    return not hallados, f"{len(hallados)} posible(s) secreto(s)", len(hallados)


def compuertas(modulo: str, pruebas: list[str]) -> dict:
    sys.path[:0] = [str(r) for r in RUTAS]
    espec = importlib.util.find_spec(modulo)
    if espec is None or espec.origin is None:
        sys.exit(f"No existe el módulo {modulo}")
    archivo = pathlib.Path(espec.origin).resolve()
    resultado_pruebas, cobertura = g_pruebas(archivo, pruebas)
    return {"Dependencias aprobadas": g_dependencias(archivo), "Pruebas": resultado_pruebas,
            "Cobertura": cobertura, "Ruff (estilo y errores)": g_ruff(archivo, pruebas),
            "Bandit (seguridad)": g_bandit(archivo), "Radon (complejidad)": g_radon(archivo),
            "Secretos en el código": g_secretos(archivo), "Arquitectura (import-linter)": g_arquitectura()}


def verificar(modulo: str, pruebas: list[str]) -> bool:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    resultado = compuertas(modulo, pruebas)
    print(f"\nCompuertas de calidad · {modulo}  (pruebas: {' '.join(pruebas)})")
    for nombre, (ok, detalle, *_) in resultado.items():
        print(f"  [{'PASA' if ok else 'FALLA'}] {nombre:<24} {detalle}")
    aprobadas = sum(ok for ok, *_ in resultado.values())
    print(f"  Resultado: {aprobadas}/{len(resultado)} compuertas aprobadas")
    salida = RESULTADOS / f"calidad_{modulo.replace('.', '_')}.json"
    salida.write_text(json.dumps({"modulo": modulo, "pruebas": pruebas,
                                  "compuertas": {k: {"ok": v[0], "detalle": v[1], "valor": v[2] if len(v) > 2 else None}
                                                 for k, v in resultado.items()}},
                                 ensure_ascii=False, indent=1), encoding="utf-8")
    return aprobadas == len(resultado)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(0 if verificar(sys.argv[1], sys.argv[2:] or ["tests"]) else 1)
