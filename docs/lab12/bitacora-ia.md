# Bitácora de IA (Lab 12, E7)

**Herramientas usadas:**
- **Claude Code 2.1.337** (Opus 5.5, modo agente) en la PC de la persona. Escribió la spec, el plan, las tareas, las
  pruebas y el código de la HU-02 (T1–T8) con `/nueva-historia` y `/implementar-tarea`, el borrador vago de E5 y la
  tarea T-A del experimento.
- **Claude (Opus 5.5), asistente de código del repositorio** en otra sesión. Adaptó las compuertas, AGENTS.md y la CI
  (E1), hizo la revisión automática del PR (E4), las correcciones T9 y T10 que decidió la persona, el análisis de E5 y
  los documentos.

Cada fila dice qué pasó, **quién o qué lo detectó** y la evidencia.

| # | Interacción | Qué pasó | Tipo | Quién lo detectó | Decisión | Evidencia |
|---|---|---|---|---|---|---|
| 1 | El asistente de código escribe los comandos `/nueva-historia` y `/implementar-tarea` (E1), copiando el formato `$1 $2` de la plantilla del docente | **Error de la IA:** esta versión de Claude Code numera los argumentos desde `$0`. `/nueva-historia hu-02 Como…` armó la ruta `specs/Como/`, y `/implementar-tarea hu-02 T1` habría leído `specs/T1/` | Error de la IA | **Claude Code**, al ejecutar el comando la primera vez | Se corrigieron los dos comandos a `$0` y `$1` antes de T1 | [sesion-ia.md](sesion-ia.md) (mensajes 1 y 5) |
| 2 | Plan de T4: subir colapso de 4 a 8 | **Error de la IA en el plan:** decía que las pruebas del servidor MCP del Lab 11 "calculan lo esperado con `puntajes`". Dos de ellas tenían el orden escrito a mano y fallaron | Error de la IA | **Las pruebas** (`agentes/mcp/pruebas`), y Claude Code se detuvo antes del commit | La persona autorizó actualizarlas (la regla cambió por su decisión). El commit lo declara | Commit `54a9df0`, sesión (mensajes 10 y 11) |
| 3 | La versión final (T1–T8) con fechas mezcladas | **Caso borde omitido:** con fechas con y sin zona horaria, `cola_de_atencion` se caía con `TypeError`. Ningún escenario lo cubría y las 7 compuertas pasaban | Error de la IA (y de la spec) | **La revisión automática del PR**, al probar casos fuera de la spec | Corregido en T10 con TDD | [revision-pr.md](revision-pr.md) IA-2, commits `7fcd8dd` y `5a9969a` |
| 4 | Borrador de un prompt vago, sin contexto (E5) | **Regla de negocio duplicada:** inventó una segunda escala de gravedad (`NIVEL`) dentro de `priorizacion.py`, el módulo compartido de RF-03. Además, no deduplica, no aparta reportes fuera de Arequipa y deja al final los reportes sin clasificar | Error de la IA | **Las pruebas de la spec** (7 de 12 escenarios fallan); la duplicación, **la revisión humana** del diff (ninguna compuerta la marca) | Se descarta el borrador (rama `e5-borrador`) | [compuertas.md](compuertas.md) |
| 5 | CI del asistente de código (E1) | **Error de la IA:** `calidad.yml` solo corría las compuertas de `priorizacion`; una regresión en la cola habría pasado el PR en verde | Error de la IA | Claude Code lo **sospechó** en T8 ("¿la CI corre lint-imports?"); **la revisión automática** lo confirmó | Se agregaron los pasos de la cola y de `indicadores`, y la compuerta de arquitectura | IA-1, commit `e80f528` |
| 6 | Pruebas de T-B, hechas a mano (E6) | Un import duplicado (`F811`) pasó las 7 compuertas porque Ruff solo revisaba el módulo. No es un error de la IA: muestra un hueco de las compuertas | Hueco de las compuertas | **La revisión automática** (`ruff check` sobre las pruebas) | Ruff también revisa las pruebas en `verificar.py` | IA-4 |
| 7 | Regla del Lab 11: `.mcp.json` lanzaba el espía con la traza dentro del repositorio | Cada sesión de Claude Code reescribía `agentes/mcp/trazas/host/mcp_trafico.jsonl`, y eso **bloqueó un `git checkout`** de la persona | Error de la IA (de un laboratorio anterior) | **La persona**, por el error de git | La traza va a una carpeta ignorada | IA-5, commit `e80f528` |
| 8 | La persona sugiere en E2 que una corrección del import de `entrada.py` "es buena evidencia" | El asistente respondió que el plan nunca tuvo ese error y que no había un "antes y después" que mostrar | Acierto de la IA | — | Se registra lo que pasó. El asistente de código también había escrito esa motivación en E5 sin verificarla, y se corrigió al leer la sesión | Sesión (mensaje 2), commit `bdc0c02` |
| 9 | Revisión del PR, hallazgo IA-3 | La spec pedía que un reporte sin foto que declara colapso quedara detrás de un leve (RI-02). La IA lo señaló como riesgo de producto | Decisión de negocio | **La revisión automática** lo señaló; **la persona** decidió | Cambiar la spec: el colapso sin foto va a "Por revisar" (T9) | IA-3, commits `72b5e30` y `f23c302` |
| 10 | Revisión del PR, hallazgo IA-8 | La IA marcó que una espera negativa se muestra como 0 sin avisar | Falso positivo | **La persona** lo descartó | Sin cambios | IA-8 |
| 11 | Experimento, T-A con Claude Code | 2 minutos, 1 prompt, 7/7 compuertas al primer intento y 0 defectos en la revisión | Acierto de la IA | — | Se usa como dato de E6, con sus limitaciones | [experimento.md](experimento.md) |

**Resumen.**
- **5 errores de la IA** (filas 1 a 5), detectados de 4 formas distintas: el propio agente al ejecutar, las pruebas, la revisión automática del PR y la revisión humana.
- **Las compuertas solas no detectaron ninguno de los errores de comportamiento** (filas 3 y 4). Los detectaron la especificación, convertida en pruebas, y la revisión.
- **Un falso positivo de la IA** (fila 10), descartado por la persona.
