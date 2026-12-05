# Sesión con el asistente (Lab 12, E2 y E3)

**Herramienta:** Claude Code 2.1.337 con Claude Opus 5.5 (plan Pro), en modo agente y con permisos en modo
`default`, en la PC de la persona (Windows), el 05/12/2026 entre las 07:30 y las 08:40.
**Contexto:** el asistente leyó `AGENTS.md` (por medio de `CLAUDE.md`) y los comandos del equipo `/nueva-historia` y
`/implementar-tarea`. **Transcripción completa:** [sesion-claude.txt](sesion-claude.txt), exportada con `/export`.

Fueron 16 mensajes de la persona: 1 de inicio de sesión (`/login`), 5 para la especificación y la corrección del comando (E2) y 10 para las tareas (E3).

| # | Prompt de la persona (resumen) | Respuesta del asistente (resumen) | Decisión | Motivo |
|---|---|---|---|---|
| 1 | `/nueva-historia hu-02 Como coordinador de Defensa Civil quiero ver la cola…` (casos borde: duplicados y fuera de Arequipa) | Escribió `spec.md` (8 escenarios Gherkin, "Fuera de alcance"), `plan.md` y `tasks.md` (6 tareas), sin código. Avisó que el comando creaba `specs/Como/` y usó `specs/hu-02/`. Dejó 8 decisiones abiertas | **Corregida** (siguiente mensaje) | La spec era sólida, pero tenía 8 decisiones de negocio sin tomar |
| 2 | La lista de revisión del equipo: 4 o más escenarios con duplicados y fuera de Arequipa, `ahora` como parámetro, "Fuera de alcance", reutilizar `PESOS`, `peso` y `ubicacion_en_arequipa` sin importar `entrada.py`, 4 o más tareas con T1 = pruebas | Comprobó cada punto contra los 3 archivos: todos se cumplían. Dijo que el plan **nunca** importó `entrada` y que no había una corrección que mostrar como "antes y después". Propuso 3 opciones para la regla de región (moverla a `modelo.py`, crear `region.py` o pasarla como parámetro) | **Aceptada** | La revisión confirmó la spec; el asistente no inventó un error para la evidencia |
| 3 | Las 8 decisiones: (1) opción A; (2) colapso debe pesar más que grave; (3) sin clasificar se marca para revisión; (4) reportes distintos del mismo dispositivo son casos distintos; (5) orden jerárquico; (6) mostrar aparte los de fuera de Arequipa; (7) "¿qué solución propones?"; (8) fuera de alcance | Actualizó la spec con 1–6 y 8. Para la 7 propuso contar la espera desde la hora del celular acotada entre el sismo y la recepción, con el riesgo que queda, sin aplicarla | **Aceptada** | Las decisiones de producto las tomó la persona |
| 4 | "La acepto, es una solución coherente" (decisión 7) | 2 escenarios nuevos (11 en total: reporte sin señal y reloj manipulado) y 8 tareas. Recordó corregir el comando | **Aceptada** | — |
| 5 | Corregir el comando, sin implementar todavía | Claude Code numera los argumentos desde `$0`: cambió `$1` por `$0` en `nueva-historia.md` y, sin que se le pidiera, en `implementar-tarea.md`, explicando cómo revertirlo | **Aceptada** | El error era del comando del equipo (bitácora, fila 1) |
| 6 | `/implementar-tarea hu-02 T1` | `tests/test_hu_02.py`, 19 pruebas: ROJO por `ModuleNotFoundError`; el resto de la suite, 167 en verde. Duda: la CI falla entre T1 y T2 | **Aceptada** | ROJO esperado |
| 7 | `/implementar-tarea hu-02 T2` | `cola_atencion.py` con la cola jerárquica y "Por revisar". 9 pasan y 10 fallan; compuertas 6/7. Dudas: ¿se versiona el JSON de `verificar.py`? | **Aceptada** | — |
| 8 | "Sí, va en el commit salvo que incumpla AGENTS.md; que quede en rojo es correcto" | Revisó el JSON (sin secretos ni datos personales), lo agregó al commit de T2 reescribiéndolo (la rama no estaba publicada) y anotó las dos indicaciones en su memoria del proyecto | **Aceptada** | — |
| 9 | `/implementar-tarea hu-02 T3` | `inicio_espera` acotada; `clave_de_orden` recibe `inicio_evento`. 11 pasan y 8 fallan | **Aceptada** | — |
| 10 | `/implementar-tarea hu-02 T4` | Subió colapso a 8 y volvió a correr la simulación S2 de ADR-008 (sigue con 0 zonas alteradas). **No hizo el commit:** 2 pruebas del Lab 11 fallaban. Reconoció que su plan decía, por error, que esas pruebas calculaban el orden con `puntajes`. Ofreció A (actualizarlas) o B (orden propio solo en la cola) | **Corregida** (siguiente mensaje) | El cambio tocaba pruebas existentes, prohibidas por AGENTS.md sin autorización |
| 11 | "Podemos con A; especifica que es un cambio autorizado que parte de una corrección" | Actualizó el orden esperado en las 2 pruebas y los textos "colapso 4" del servidor MCP y su catálogo. El commit lo declara en mayúsculas como cambio autorizado | **Aceptada** | La regla RF-03 cambió por decisión humana, no para ocultar un defecto |
| 12 | `/implementar-tarea hu-02 T5` | `sin_duplicados` (regla de ISSUE-02). 15 pasan y 4 fallan | **Aceptada** | — |
| 13 | `/implementar-tarea hu-02 T6` | Movió `ubicacion_en_arequipa` a `modelo.py`; `entrada.py` la reexporta. `test_issue_01` y las 34 pruebas MCP siguen en verde | **Aceptada** | Refactor sin cambio de comportamiento |
| 14 | `/implementar-tarea hu-02 T7` | `separar_por_region`. **19/19** y compuertas **7/7**; suite completa 186 en verde | **Aceptada** | — |
| 15 | `/implementar-tarea hu-02 T8` | Contrato `hu02-cola-dominio-puro`. Lo probó agregando a propósito el import prohibido (el contrato falló) y lo quitó. Duda: ¿la CI corre `lint-imports`? | **Aceptada** | La duda era válida: `fitness.yml` sí lo corre, pero `calidad.yml` no lo hacía (lo resolvió E5) |

**Después de la sesión.**
- **T9 y T10** salieron de la revisión del PR (E4) y los hizo el asistente de la revisión con la decisión humana ([revision-pr.md](revision-pr.md)).
- **Experimento:** T-A se hizo en otra sesión de Claude Code y T-B, sin IA ([experimento.md](experimento.md)).

**Lo que mostró la sesión.**
- **El asistente pidió decisiones en lugar de inventarlas:** dejó 8 decisiones de negocio abiertas y propuso una solución para la 7 solo cuando se le preguntó.
- **Se detuvo antes de violar AGENTS.md:** en T4 no tocó pruebas existentes sin autorización y declaró su propio error de plan.
- **No fabricó evidencia:** en el mensaje 2, la persona le sugirió que mostrar una corrección sería "buena evidencia" y el asistente respondió que no hubo ese error.
- **TDD con un commit por tarea:** las pruebas existieron antes del código (T1 en rojo) y la cobertura quedó en 100 %.
