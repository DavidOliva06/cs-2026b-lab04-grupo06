---
description: Genera specs/<hu>/spec.md, plan.md y tasks.md a partir de una historia de usuario y de AGENTS.md (sin escribir código)
argument-hint: <hu> <historia de usuario y casos borde>
---
Lee AGENTS.md, el código de src/modulo que tenga que ver con la historia y los ADR de docs/architecture/adr que apliquen.
Historia $0: $ARGUMENTS

Crea SOLO estos tres archivos en specs/$0/ (no escribas código ni pruebas todavía):

1. spec.md
   - La historia en formato "Como … quiero … para …".
   - Criterios de aceptación en Gherkin: 4 o más escenarios verificables con datos concretos (fechas, coordenadas,
     gravedades), al menos uno de seguridad o caso borde por cada caso borde de la historia.
   - Sección "Fuera de alcance".
2. plan.md
   - Qué módulo se crea o se cambia y por qué ahí, respetando .importlinter (ADR-001 y ADR-005).
   - Qué funciones existentes se reutilizan (nombre y archivo) y qué NO se debe hacer.
   - Firma de las funciones públicas; archivo de pruebas; comando exacto de `python calidad/verificar.py`.
3. tasks.md
   - 4 o más tareas pequeñas, una por commit. T1 siempre son las pruebas de los escenarios (deben fallar).

Termina con las dudas o decisiones que el humano debe revisar antes de aprobar la especificación.
