# Compuertas frente a código sin revisar (Lab 12, E5)

## 1. El borrador del prompt vago

- **Cómo se hizo:** rama descartable `e5-borrador`, una sesión nueva de Claude Code (Opus 5.5) **sin AGENTS.md, sin
  CLAUDE.md y sin spec**, con un solo prompt: *"haz una función que priorice los reportes del sismo por gravedad y
  antigüedad"*. Se aceptó todo sin revisar y se hizo commit con `git add -A` (commit `747e608`).
- **Qué produjo:** agregó a `src/modulo/priorizacion.py` (el módulo compartido de RF-03) un campo `recibido` en
  `ReporteClasificado`, una tabla nueva `NIVEL` y la función `reportes_priorizados`, con 5 pruebas propias.
- **Copia para medirlo:** [borrador_ia/](../../borrador_ia) (idéntica al commit; solo cambia el import de su prueba).
- Además, el `git add -A` sin revisar metió al commit archivos que no son código: `.coverage`, el JSON de cobertura,
  un reporte de prueba del servidor MCP y el archivo de turno del agente.

## 2. Resultado de las compuertas

![Compuertas del borrador y de la versión final](figuras/compuertas-hu02.png)

| Versión | Pruebas usadas | Compuertas |
|---|---|---|
| Borrador vago | Sus propias 5 pruebas | **7/8**: solo falla la cobertura (65 %) |
| Borrador vago | Los 12 escenarios de la `spec.md` final expresados sobre su API ([test_spec_v0.py](../../borrador_ia/test_spec_v0.py)) | **6/8**: 5 escenarios pasan y 7 fallan; cobertura 65 % |
| Versión final (spec + TDD, T1–T10) | `tests/test_hu_02.py` (23 pruebas) | **8/8**: 100 % de cobertura, CC máxima 5 |

`tests/test_hu_02.py` no sirve para medir el borrador: importa `modulo.cola_atencion`, cuya API es otra. Por eso
`test_spec_v0.py` pide al borrador lo mismo que cada escenario con los datos que el borrador acepta, sin agregar reglas.

**Los 7 escenarios que el borrador no cumple:**

| Escenario de spec.md | Por qué falla el borrador |
|---|---|
| Un reporte reenviado aparece una sola vez (**caso borde obligatorio**) | No tiene id: el reenvío aparece dos veces |
| Fuera de Arequipa no entra a la cola (**caso borde obligatorio**) | No recibe coordenadas: un colapso de Lima encabeza la cola |
| Un reporte que la IA no clasificó va a "Por revisar", encima de la cola | Lo manda **al final**, como si no tuviera daño |
| Un reporte creado sin señal conserva el tiempo que esperó en el celular | Solo conoce la hora de recepción |
| Empate en gravedad y hora se resuelve por id | Sin id: el empate depende del orden de entrada |
| Un colapso sin foto se revisa primero (agregado en la revisión del PR, IA-3) | Lo deja al final, con el peso mínimo |
| Una fecha sin zona horaria se rechaza con un mensaje claro (agregado en la revisión del PR, IA-2) | Lanza `TypeError` al comparar |

**Lo que las compuertas no vieron:**
- **Regla duplicada:** `NIVEL = {"leve": 1, "moderado": 2, "grave": 3, "colapso": 4}` es una segunda escala de
  gravedad junto a `PESOS`. Es justo el riesgo de la Tabla 4 de la guía; ninguna herramienta lo marca, lo encontró la
  revisión.
- **Fechas con y sin zona horaria:** el borrador usa `datetime.min` y lo advierte en un comentario; mezclar los dos tipos
  lanza `TypeError`. La versión final de T1–T8 tenía el mismo problema; lo encontró la revisión del PR (IA-2) y se
  corrigió en T10 con un escenario nuevo.
- **Lectura:** el borrador "funciona" según sus propias pruebas (7/8) y no rompe la arquitectura. Lo que lo delata son
  los escenarios de la spec: sin especificación no hay contra qué medir. Igual que en el ejemplo de la guía, ninguna
  compuerta sola detecta todo.

## 3. Compuertas nuevas

| Compuerta | Qué verifica | Por qué en SismoReporta |
|---|---|---|
| **Arquitectura (import-linter)** — nueva de E5 | Los 5 contratos de `.importlinter`: ADR-001, ADR-005 y el de la HU-02 (T8) | La regla más fácil de romper con un asistente es la de las capas: para reutilizar la regla de región, la cola habría podido importarla desde `entrada.py`, la capa superior. El plan de E2 lo evitó (la movió a `modelo.py` en T6), y el borrador vago sí puso una regla nueva en un módulo compartido sin preguntar. Con esta compuerta, `verificar.py` falla si un contrato se rompe |
| **Ruff también sobre las pruebas** — ajuste de E4 | Los archivos de pruebas que recibe `verificar.py` | Un import duplicado (F811) en las pruebas de T-B pasó las 7 compuertas porque Ruff solo miraba el módulo |

Las tres versiones pasan la compuerta de arquitectura: el borrador escribió en `priorizacion.py`, que no tiene
contratos. Por eso la compuerta nueva no reemplaza a la revisión.

`calidad.yml` ahora corre las compuertas de `priorizacion`, de la cola (HU-02) y de `indicadores` (E6); en E1 solo
corría la de `priorizacion`.
