# Revisión del Pull Request de la HU-02 (Lab 12, E4)

**PR:** `lab12-ia` → `main`. Cambios revisados: `main..lab12-ia` (spec, T1–T8, experimento y herramientas de calidad).
**Lista usada:** [calidad/revision_pr.md](../../calidad/revision_pr.md).

## 1. Revisión automática (IA)

- **Quién:** Claude (Opus 5.5), el asistente de código de este repositorio, en una sesión distinta de la que escribió
  el código (Claude Code en la PC de la persona). Leyó el diff completo, ejecutó las compuertas y probó casos que la
  spec no cubre.
- **Limitación:** es el mismo modelo que generó el código. Una revisión con otro modelo (por ejemplo, la revisión de
  Copilot en GitHub) daría una segunda opinión más independiente.

| # | Severidad | Hallazgo | Evidencia | Estado |
|---|---|---|---|---|
| IA-1 | Alta | **La CI no ejecutaba las compuertas de la historia.** `calidad.yml` solo corría las de `priorizacion`; un cambio que rompiera la cola o `indicadores` habría pasado el PR en verde | `.github/workflows/calidad.yml` (E1) | Corregido: se agregaron los pasos de `cola_atencion` e `indicadores` (commit `e80f528`) |
| IA-2 | Media | **Fechas con y sin zona horaria lanzan `TypeError`.** `cola_de_atencion` resta y compara `ahora`, `inicio_evento`, `recibido_en` y `creado_en` sin comprobar que todas sean del mismo tipo. Con `recibido_en` en UTC y `ahora` sin zona: `TypeError: can't subtract offset-naive and offset-aware datetimes`. Es un caso borde omitido: ningún escenario lo cubre | Reproducido con un script sobre `modulo.cola_atencion` | **Corregido en T10** por decisión humana: escenario nuevo en `spec.md`, 4 pruebas en rojo (`7fcd8dd`) y `validar_fechas` (`5a9969a`) |
| IA-3 | Media (producto) | **Un reporte sin foto que declara "colapso" queda detrás de un leve con foto más antiguo.** `peso()` le da 1 por RI-02, el mismo peso que un leve, y la antigüedad desempata. El escenario "sin foto no se adelanta" lo exige, pero puede ser una persona atrapada sin foto | `cola_de_atencion([colapso_sin_foto, leve_mas_antiguo])` → `[leve, colapso]` | **Corregido en T9** por decisión humana: el colapso sin foto va a "Por revisar"; se cambió el escenario de seguridad de `spec.md` y su prueba (`72b5e30`, rojo) y `requiere_revision` (`f23c302`) |
| IA-4 | Baja | **Import duplicado en las pruebas de T-B** (`F811`): `reportes_por_gravedad` se importaba dos veces. Pasó las 7 compuertas porque Ruff solo revisaba el módulo | `ruff check tests/test_indicadores.py` | Corregido: se quitó el import repetido (sin tocar ninguna aserción) y Ruff ahora revisa también las pruebas (`e80f528`) |
| IA-5 | Baja | **Cada sesión de Claude Code reescribía la evidencia del Lab 11.** `.mcp.json` lanzaba el espía con la traza en `agentes/mcp/trazas/host/`, y aparecía modificada en cada `git status` | `git status` de la persona, 05/12 | Corregido: la traza va a `agentes/mcp/trazas/host-ultima/`, ignorada por git (`e80f528`) |
| IA-6 | Baja | **T-B no tiene commit propio.** Quedó dentro de "E6: datos del experimento" (`a7cfdfb`), así que la historia no separa la tarea de sus datos | `git show --stat a7cfdfb` | Se documenta; no se reescribe el historial ya publicado |
| IA-7 | Información | **El cambio de RF-03 (colapso 4 → 8) toca el Lab 11.** Está bien hecho: lo pidió la persona (decisión 2), T4 se detuvo antes de modificar 2 pruebas del servidor MCP, pidió autorización, volvió a correr la simulación S2 de ADR-008 y actualizó la descripción de `prioridades` | Commit `54a9df0`, sesión (T4) | Sin cambios |
| IA-8 | Información | **`minutos_en_espera` oculta un `ahora` equivocado.** Si `ahora` es anterior a la recepción, `max(0, …)` devuelve 0 sin avisar | Lectura de `_entrada` | **Falso positivo** según la revisión humana: no se cambia |

**Lista de verificación según la revisión automática:**
- [x] Implementa solo lo pedido y coincide con los 11 escenarios de `spec.md` (19 pruebas en verde) en el momento de la revisión.
- [x] Las pruebas se escribieron antes (T1 en rojo, `6a9c2d1`). Las 2 pruebas existentes que cambiaron (Lab 11) se cambiaron con autorización explícita y está escrito en el commit.
- [x] Reutiliza `peso`, `ReporteClasificado` y `ubicacion_en_arequipa` (movida a `modelo.py`, sin copiar el rectángulo); la regla de duplicados es la de ISSUE-02.
- [x] Ninguna dependencia nueva (`collections`, `dataclasses`, `datetime`, aprobadas).
- [x] Sin `shell=True`, `eval`, `exec`, SQL ni rutas armadas con datos externos; sin secretos.
- [ ] El equipo entiende y puede explicar cada línea → **lo responde la revisión humana**.
- [x] Compuertas: 8/8 en `cola_atencion`, `priorizacion` e `indicadores`; 5 contratos de import-linter cumplidos.
- [x] Los commits de T1–T8 indican la asistencia (`Asistencia-IA: Claude Code …`).

## 2. Revisión humana

- **Quién:** Oliva Valdivia David Alexander (laboratorio individual: la persona que dirigió a Claude Code revisa el PR).
- **Cómo:** leyó el diff del PR en GitHub con [calidad/revision_pr.md](../../calidad/revision_pr.md) y la revisión
  automática a la vista, y respondió las preguntas de la lista.

**¿Puede explicar el código? (requisito para fusionar).** Su explicación de `cola_de_atencion`, con sus palabras:

> "Construye la cola de atención de reportes. Elimina primero los duplicados por id, y aparta los que están afuera de
> la región Arequipa. Los reportes dentro de la región se dividen en revisar y la cola principal, ordena
> jerárquicamente por mayor peso de gravedad, mayor tiempo de espera y desempate por id; se usa una acotación para
> calcular los minutos de espera sin confiar en el reloj del usuario."

Coincide con el código: `sin_duplicados` → `separar_por_region` → `requiere_revision` → `clave_de_orden`
(`-peso`, `inicio_espera`, `id`), con `inicio_espera` acotada entre el sismo y la recepción.

**Decisiones sobre los hallazgos que cambian el comportamiento:**

| Hallazgo | Decisión humana | Resultado |
|---|---|---|
| IA-2 (fechas sin zona horaria) | **Corregir** | T10: `ValueError` que nombra el campo y el id |
| IA-3 (colapso sin foto detrás de un leve) | **Mandarlo a "Por revisar"** | T9: cambia el escenario de seguridad de la spec |
| IA-8 (`ahora` anterior a la recepción da 0) | **Falso positivo** | Sin cambios |

**Hallazgos propios:** ninguno adicional a los de la revisión automática. Su revisión se apoyó en la lista y en el
diff; las decisiones de producto importantes (colapso pesa 8, la sección "Por revisar", la región en `modelo.py`, la
lista "Fuera de Arequipa") ya las había tomado en E2, al revisar la spec que propuso Claude Code
([sesion-ia.md](sesion-ia.md)).

**Lista de verificación (humana):** las 8 casillas marcadas después de T9 y T10, con la CI en verde.

## 3. Comparación

| | Revisión automática (IA) | Revisión humana |
|---|---|---|
| Hallazgos | 8: 1 alta, 2 medias, 3 bajas, 2 informativos | 0 propios; 3 decisiones sobre los de la IA |
| Encontró | Lo que exige ejecutar código o leer todo el diff: la CI incompleta, la `TypeError` de zonas horarias, el F811 que ninguna compuerta vio, la traza del Lab 11 reescrita | Si el comportamiento es el que quiere Defensa Civil: el colapso sin foto debe revisarse antes |
| Falsos positivos | 1 de 8 (IA-8), descartado por la persona | — |
| Lo que solo hizo la persona | — | Explicar el código (condición para fusionar) y decidir qué es un defecto y qué es una regla del negocio |

**¿Coincidieron?** En los 2 hallazgos de comportamiento que se corrigieron, sí: la IA los señaló y la persona decidió
corregirlos. No coincidieron en IA-8: para la persona, que `ahora` sea anterior a la recepción no ocurre en el uso real
(lo pone el servidor), así que mostrar 0 minutos es aceptable.

**Lectura:** la IA fue buena encontrando casos borde y huecos de las herramientas, que exigen ejecutar o leer mucho. La
persona fue indispensable para lo que es una decisión del negocio: IA-3 no era un error del código (la spec pedía
exactamente eso), sino una regla que la persona cambió al ver la consecuencia. Por eso el PR exige las dos revisiones.
