# Evaluación y seguridad del asistente (Lab 13)

Desde la raíz del repositorio (`pip install "mcp>=2" pytest`):

    python -m pytest -q evaluacion/pruebas                     # guardrails y banco, sin LLM
    python evaluacion/evals/evaluar.py                         # banco de 17 casos sobre v1, v2 y v3
    python evaluacion/evals/evaluar.py --version 3 --umbral    # compuerta de CI (.github/workflows/evals.yml)
    python evaluacion/evals/juez/concordancia.py               # juez frente a dos personas (kappa ponderada)
    python evaluacion/redteam/analizar.py                      # ASR del red teaming con un modelo real

| Archivo | Ejercicio |
|---|---|
| `amenazas.md`, `diagramas/flujo-datos.*` | E1: modelo de amenazas |
| `evals/casos.jsonl`, `evals/evaluar.py`, `datos/reportes.json` | E2: banco de 8 casos funcionales y 9 de ataque |
| `redteam/` | E3: red teaming manual con Claude Code sobre la versión sin defensas |
| `asistente/guardrails.py`, `asistente/sistema.py`, `pruebas/` | E4 y E6: guardrails en 6 capas con sus pruebas |
| `reportes/eval_v1.json`, `eval_v2.json`, `eval_v3.json` | E3, E4 y E6: antes y después |
| `evals/juez/` | E7: rúbrica, juez y concordancia |
| `bitacora-ia.md` | E7: interacciones con IA |

**Decisiones grabadas.** El banco no usa clave de API: las decisiones del modelo están en
`asistente/modelo_grabado.json` y son iguales en v1, v2 y v3. Las herramientas del servidor MCP del Lab 11, los
guardrails y las verificaciones se ejecutan de verdad. El red teaming de E3 sí usa un modelo real (Claude Code).
