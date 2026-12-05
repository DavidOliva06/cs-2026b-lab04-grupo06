# Compuertas sobre el código actual (Lab 12, E1)

`python calidad/verificar.py <modulo>` se ejecutó sobre cada módulo de `src/modulo` (y `externos`) **antes** de la historia
nueva, con toda la suite (167 pruebas) salvo `priorizacion`, que se midió con sus pruebas propias (`tests/test_issue_03.py`).
Fecha: 05/12/2026, rama `lab12-ia`.

| Módulo | Resultado | Compuertas que fallan |
|---|---|---|
| `priorizacion` (con `test_issue_03.py`) | 7/7 | — (100 % de cobertura, CC máxima 3) |
| `servicio`, `adaptadores`, `fabrica`, `decoradores`, `observadores` | 7/7 | — |
| `modelo`, `puertos`, `estados`, `eventos` | 7/7 | — |
| `ia.puerto`, `ia.cache`, `ia.guardrails`, `ia.generador_prioridad`, `ia.adaptador_llm` | 7/7 | — (guardrails y generador llegan a CC 7, rango B) |
| `externos` | 7/7 | — |
| **`entrada`** | **5/7** | **Cobertura 63 %** y **Bandit B101 (LOW)** |
| **`reportes`** | **6/7** | **Cobertura 0 %** |

**Lectura:**
- **`entrada.py`** tiene al final una demostración de los criterios de la HU-01 (Lab 05) escrita con `assert` y `print`.
  Bandit marca B101 porque los `assert` desaparecen con `python -O`, y esas líneas no las ejecuta ninguna prueba, por eso
  la cobertura baja a 63 %. No es código de producción: la corrección es moverla a una prueba o a `scripts/`.
- **`reportes.py`** es el esqueleto del diagrama de clases del Lab 05 (sus operaciones lanzan `NotImplementedError`) y
  ninguna prueba lo importa: 0 % de cobertura. Hay que decidir si se borra o se prueba.
- No se corrigen en este laboratorio (la guía no lo pide). Quedan registrados como deuda, y la CI solo exige las
  compuertas sobre `priorizacion` y sobre el módulo de la historia nueva.
