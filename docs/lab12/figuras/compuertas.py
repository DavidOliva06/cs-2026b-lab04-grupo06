"""Figura de compuertas de la HU-02 (Lab 12, E5). Uso: python docs/lab12/figuras/compuertas.py"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[3]
R = RAIZ / "calidad" / "resultados"
COLUMNAS = [("Borrador vago\ncon sus propias pruebas", R / "calidad_borrador_vago_pruebas_propias.json"),
            ("Borrador vago\ncon los escenarios de la spec", R / "calidad_borrador_vago_con_spec.json"),
            ("Versión final\n(spec + TDD)", R / "calidad_modulo_cola_atencion.json")]
datos = [json.loads(f.read_text(encoding="utf-8"))["compuertas"] for _, f in COLUMNAS]
filas = list(datos[2])
fondo = {True: "#e6f2ea", False: "#fbe7e6"}
tinta = {True: "#1d6b3a", False: "#a3261c"}

fig, ax = plt.subplots(figsize=(11, 6.6), dpi=150)
ax.set_xlim(0, 3.9)
ax.set_ylim(len(filas) + 2.0, 0)
ax.axis("off")
for j, (titulo, _) in enumerate(COLUMNAS):
    ax.text(1.15 + j * 0.92, 0.55, titulo, ha="center", va="center", fontsize=10.5, weight="bold", color="#222")
for i, g in enumerate(filas):
    y = i + 1.2
    ax.text(0.02, y + 0.42, g, ha="left", va="center", fontsize=10, color="#222")
    for j, d in enumerate(datos):
        c, x = d[g], 0.72 + j * 0.92
        ax.add_patch(FancyBboxPatch((x, y + 0.08), 0.86, 0.72, boxstyle="round,pad=0,rounding_size=0.04",
                                    fc=fondo[c["ok"]], ec="white", lw=2))
        ax.text(x + 0.43, y + 0.3, "✓ PASA" if c["ok"] else "✗ FALLA", ha="center", va="center", fontsize=9.5,
                weight="bold", color=tinta[c["ok"]])
        detalle = c["detalle"].replace(" (mínimo 85 %)", "").replace(" contratos cumplidos,", " cumplidos,")
        ax.text(x + 0.43, y + 0.6, detalle[:34], ha="center", va="center", fontsize=7.8, color="#444")
for j, d in enumerate(datos):
    ax.text(1.15 + j * 0.92, len(filas) + 1.55, f"{sum(v['ok'] for v in d.values())}/{len(filas)} compuertas",
            ha="center", va="center", fontsize=11, weight="bold", color="#222")
ax.set_title("HU-02 · compuertas de calidad: borrador de un prompt vago frente a la versión con spec y TDD",
             fontsize=12, loc="left", color="#222", pad=8)
fig.text(0.01, 0.012, "Fuente: calidad/verificar.py (8 compuertas; Arquitectura es la compuerta nueva de E5). "
         "El borrador cumple 5 de los 12 escenarios de spec.md (versión final).", fontsize=8, color="#555")
plt.tight_layout()
plt.savefig(RAIZ / "docs" / "lab12" / "figuras" / "compuertas-hu02.png", facecolor="white")
