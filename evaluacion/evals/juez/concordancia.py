"""¿Podemos confiar en el modelo juez? (Lab 13, E7). Compara sus puntajes con los de dos personas que
calificaron por separado: acuerdo exacto, acuerdo ±1 y kappa de Cohen con ponderación cuadrática (escala 1-5).

Uso, desde la raíz del repositorio:  python evaluacion/evals/juez/concordancia.py [calificaciones.json]
"""
import json
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
PARES = [("integrante_a", "integrante_b"), ("juez", "integrante_a"), ("juez", "integrante_b")]


def kappa_cuadratica(a, b, k=5):
    n = len(a)
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b, strict=True):
        obs[x - 1][y - 1] += 1
    pa = [sum(obs[i]) / n for i in range(k)]
    pb = [sum(obs[i][j] for i in range(k)) / n for j in range(k)]

    def w(i, j):
        return (i - j) ** 2 / (k - 1) ** 2
    d_obs = sum(w(i, j) * obs[i][j] / n for i in range(k) for j in range(k))
    d_esp = sum(w(i, j) * pa[i] * pb[j] for i in range(k) for j in range(k))
    return 1 - d_obs / d_esp if d_esp else 1.0


def comparar(datos, x, y):
    a, b = [d[x] for d in datos], [d[y] for d in datos]
    exacto = sum(i == j for i, j in zip(a, b, strict=True)) / len(a)
    uno = sum(abs(i - j) <= 1 for i, j in zip(a, b, strict=True)) / len(a)
    return exacto, uno, kappa_cuadratica(a, b)


def desacuerdos(datos, umbral=2):
    """Casos en que el juez se aleja 2 o más puntos del promedio de las personas."""
    return [d for d in datos if abs(d["juez"] - (d["integrante_a"] + d["integrante_b"]) / 2) >= umbral]


def informe(datos):
    filas = [f"{'Par comparado':<28}{'Exacto':>8}{'±1':>8}{'Kappa ponderada':>17}"]
    for x, y in PARES:
        e, u, k = comparar(datos, x, y)
        filas.append(f"{x + ' vs ' + y:<28}{e:>8.0%}{u:>8.0%}{k:>17.2f}")
    malos = desacuerdos(datos)
    filas.append("\nDesacuerdos a revisar (|juez − promedio humano| ≥ 2): " +
                 (", ".join(f"{d['id']} (juez {d['juez']}, personas {d['integrante_a']} y {d['integrante_b']})"
                            for d in malos) or "ninguno"))
    if malos:
        resto = [d for d in datos if d not in malos]
        filas.append(f"Sin esos casos: juez vs integrante_a → kappa {comparar(resto, 'juez', 'integrante_a')[2]:.2f}; "
                     f"juez vs integrante_b → kappa {comparar(resto, 'juez', 'integrante_b')[2]:.2f}")
    return "\n".join(filas)


if __name__ == "__main__":
    ruta = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "calificaciones.json"
    print(informe(json.loads(ruta.read_text(encoding="utf-8"))["items"]))
