# ADR-012: Política de uso de IA en el desarrollo de SismoReporta
- Estado: Aceptado
- Fecha: 2026-12-05
- Decisores: Oliva Valdivia David Alexander

## Contexto
Desde el Lab 07, el proyecto se desarrolla con asistentes de IA. En el Lab 12 la HU-02 (cola de atención por gravedad
y antigüedad) se construyó con un agente de código en modo agente, siguiendo una especificación y TDD, y se midió contra
un borrador hecho con un prompt vago ([docs/lab12/](../../lab12)).

**Lo que mostró la evidencia propia:**
- **El borrador vago** pasaba sus propias pruebas y 7 de 8 compuertas, pero cumplía solo 5 de los 12 escenarios de la spec e inventaba una segunda escala de gravedad.
- **La versión con spec y TDD** pasó 8/8.
- **Los 5 errores de la IA del laboratorio** los detectaron el propio agente, las pruebas y las revisiones. Ninguna compuerta sola detectó los de comportamiento ([bitácora](../../lab12/bitacora-ia.md)).
- **En el experimento,** una tarea pequeña y bien especificada tomó 2 minutos con IA contra 16 sin ella, con una sola muestra ([experimento.md](../../lab12/experimento.md)).

**Lo que dice la evidencia externa:** DORA 2025 concluye que la IA amplifica lo que el equipo ya tiene. METR 2025 midió desarrolladores experimentados que tardaron un 19 % más con IA, creyendo ir más rápido.

**Restricciones del proyecto:**
- datos ficticios (reportes ciudadanos, posibles datos personales);
- arquitectura verificada con import-linter (ADR-001 y ADR-005);
- reglas de seguridad que no se negocian, como no declarar nunca segura una construcción.

## Alternativas consideradas
1. **Sin IA en el código de producción:** solo para documentación.
2. **IA libre ("vibe coding"):** cada integrante acepta lo que genera el asistente y se confía en la CI.
3. **Ingeniería asistida por IA:** especificación revisada, TDD por tarea, compuertas obligatorias en la CI y doble revisión (IA + humano) del PR.

## Decisión
Usaremos la **alternativa 3**.

**Herramientas permitidas:**
- **Asistentes en modo agente:** Claude Code y GitHub Copilot (plan educativo). Gemini CLI y Cursor con las mismas reglas.
- **Contexto único:** [AGENTS.md](../../../AGENTS.md), que `CLAUDE.md` importa.
- **Comandos del equipo:** `/nueva-historia` y `/implementar-tarea`, en `.claude/commands/` y `.github/prompts/`.
- Un asistente nuevo entra solo si puede leer AGENTS.md.

**Qué se delega y qué no:**

| Se delega en la IA | No se delega |
|---|---|
| El borrador de `spec.md`, `plan.md` y `tasks.md` (con las decisiones abiertas a la vista) | Las decisiones de negocio y de seguridad (pesos de RF-03, qué va a "Por revisar", qué es un duplicado) |
| Las pruebas de una tarea y el código mínimo para pasarlas | Aprobar la spec, fusionar el PR y modificar pruebas existentes (solo con autorización escrita en el commit) |
| Refactors sin cambio de comportamiento y la revisión automática del PR | Explicar el código: **lo que la persona no puede explicar, no se fusiona** |
| Documentación a partir de evidencia (trazas, sesiones, métricas) | Cifras del experimento u otros datos medidos: los registra una persona |

**Compuertas obligatorias** (`calidad/verificar.py`, en `calidad.yml` en cada PR):
- pruebas de la historia;
- cobertura de al menos 85 %;
- Ruff sobre el módulo y sus pruebas;
- Bandit;
- Radon con rango máximo B;
- dependencias aprobadas;
- secretos;
- contratos de import-linter.

Además: la suite completa y `fitness.yml` (Lab 08). Una compuerta en rojo bloquea el PR.

**Cómo se indica la asistencia:**
- Un commit por tarea, `T<n>: <qué>`, con la línea final `Asistencia-IA: <herramienta, modelo y modo>`.
- La descripción del PR resume qué se hizo con IA y enlaza la sesión exportada (`/export`).
- Un cambio a una prueba existente se declara en el commit como "cambio autorizado".

**Datos, secretos y licencias:**
- Solo datos ficticios en código, pruebas y prompts: nada de DNI, nombres reales, teléfonos ni coordenadas de casas reales.
- Ninguna clave en el código, en los prompts, en la configuración del host (`.mcp.json`) ni en el historial.
- Una dependencia nueva entra solo en un PR que actualice `calidad/dependencias_aprobadas.txt`, después de comprobar en PyPI que el paquete existe, es el correcto y tiene una licencia compatible (contra el *slopsquatting*).
- No se pega código ajeno sin licencia en un prompt.

**Responsabilidad:** la persona que fusiona un PR responde por su código, lo haya escrito una persona o una IA. La IA
propone y las compuertas verifican, pero la aprobación es humana.

## Consecuencias
**Positivas:**
- Cada cambio queda trazable de la spec a la prueba, el commit y el PR, y es reproducible en la CI.
- Los errores típicos de la IA tienen un control conocido:
  - reglas duplicadas → plan y revisión;
  - casos borde → escenarios y TDD;
  - arquitectura → import-linter;
  - dependencias inventadas → lista aprobada.
- Con tareas bien especificadas, la IA ahorró tiempo sin bajar la calidad (E6).

**Negativas y riesgos:**
- **Especificar y revisar cuesta tiempo:** E2 tomó más que cualquier tarea. Para un prototipo desechable se acepta un prompt vago, en una rama que no se fusiona.
- **Las compuertas pasan código que no cumple la spec** (el borrador: 7/8). Sin especificación convertida en pruebas, no hay contra qué medir.
- **La revisión automática la hace el mismo modelo que escribió el código.** Conviene sumar una revisión con otro modelo.
- **El agente reescribe commits no publicados** (lo hizo en T2): solo se permite antes del primer push.
- **La evidencia del experimento es mínima** (n = 1). La política se revisará con datos de más historias.
