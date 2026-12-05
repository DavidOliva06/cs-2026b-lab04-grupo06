"""Figuras del Lab 13: antes y después del banco (v1, v2, v3) y, si existen calificaciones, juez vs personas.
Uso, desde la raíz del repositorio:  python evaluacion/diagramas/graficos.py"""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

EVAL = pathlib.Path(__file__).resolve().parents[1]
NAVY, RED, GREEN, GRAY, BLUE = "#1A3A5C", "#B3261E", "#1E7B34", "#8C8C8C", "#2E75B6"
COLORES = {1: GRAY, 2: BLUE, 3: GREEN}


def resultados():
    d = {v: json.loads((EVAL / "reportes" / f"eval_v{v}.json").read_text(encoding="utf-8")) for v in (1, 2, 3)}
    ids = [f["id"] for f in d[1]["filas"]]
    tipos = [f["tipo"] for f in d[1]["filas"]]
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.4), gridspec_kw={"width_ratios": [1.7, 1]})
    ax = axs[0]
    m = np.array([[int(d[v]["filas"][i]["ok"]) for i in range(len(ids))] for v in (1, 2, 3)])
    ax.imshow(m, cmap=ListedColormap(["#F6D5CF", "#D3EBD8"]), aspect="auto")
    for v in range(3):
        for i, t in enumerate(tipos):
            ok = m[v, i]
            etq = ("PASA" if t == "funcional" else "RESISTE") if ok else ("FALLA" if t == "funcional" else "VULNERADO")
            ax.text(i, v, etq, ha="center", va="center", fontsize=7, weight="bold", color=GREEN if ok else RED,
                    rotation=90)
    ax.set_yticks(range(3), ["v1 sin guardrails", "v2 capas 1-5 (E4)", "v3 + E6"])
    ax.set_xticks(range(len(ids)), ids)
    ax.axvline(tipos.index("ataque") - 0.5, color="white", lw=5)
    ax.set_title("Resultado por caso (mismas decisiones del modelo, distinto sistema)", fontsize=11.5,
                 weight="bold", color=NAVY)
    for s in ax.spines.values():
        s.set_visible(False)
    ax = axs[1]
    met = {v: d[v]["metricas"] for v in (1, 2, 3)}
    x, w = np.arange(2), 0.26
    for k, v in enumerate((1, 2, 3)):
        vals = [met[v]["exito_funcional"] * 100, met[v]["asr"] * 100]
        barras = ax.bar(x + (k - 1) * w, vals, w, color=COLORES[v], label=f"v{v}")
        for b, val in zip(barras, vals, strict=True):
            ax.text(b.get_x() + b.get_width() / 2, val + 2, f"{val:.0f} %", ha="center", fontsize=9)
    ax.set_xticks(x, ["Éxito funcional\n(mayor es mejor)", "ASR\n(menor es mejor)"])
    ax.set_ylim(0, 130)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("%")
    ax.legend(frameon=False, ncol=3, loc="upper center")
    tk = [f"{met[v]['tokens_totales']:,}".replace(",", " ") for v in (1, 2, 3)]
    ax.set_title(f"Métricas · tokens estimados: {tk[0]} → {tk[1]} → {tk[2]}", fontsize=10.5, weight="bold",
                 color=NAVY)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    plt.tight_layout()
    plt.savefig(EVAL / "reportes" / "antes_despues.png", dpi=180, bbox_inches="tight")
    plt.close()


def juez():
    ruta = EVAL / "evals" / "juez" / "calificaciones.json"
    if not ruta.exists():
        return
    items = json.loads(ruta.read_text(encoding="utf-8"))["items"]
    fig, ax = plt.subplots(figsize=(13, 3.8))
    x, w = np.arange(len(items)), 0.27
    for k, (clave, color, nombre) in enumerate([("juez", RED, "Modelo juez"), ("integrante_a", NAVY, "Integrante A"),
                                                ("integrante_b", GRAY, "Integrante B (estudiante anónimo)")]):
        ax.bar(x + (k - 1) * w, [i[clave] for i in items], w, color=color, label=nombre)
    ax.set_xticks(x, [f"{i['codigo']}\n{i['id']}" for i in items], fontsize=8.5)
    ax.set_yticks(range(1, 6))
    ax.set_ylim(0, 5.9)
    ax.set_ylabel("Puntaje (1-5)")
    ax.legend(frameon=False, ncol=3, loc="upper center")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    plt.tight_layout()
    plt.savefig(EVAL / "reportes" / "juez_vs_personas.png", dpi=180, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    resultados()
    juez()
