# Mini experimento de productividad (Lab 12, E6)

**Diseño.** Dos tareas de tamaño parecido sobre el mismo módulo nuevo, `src/modulo/indicadores.py`
([tareas-experimento.md](tareas-experimento.md)), cada una con sus pruebas primero y hasta las compuertas en verde.
Laboratorio individual, así que no hubo cruce entre integrantes: la misma persona hizo **T-A con Claude Code**
(Opus 5.5, modo agente, con AGENTS.md) y después **T-B sin IA**. Los datos son los que registró la persona en
[calidad/experimento.csv](../../calidad/experimento.csv); en la fila de T-B los minutos y las iteraciones estaban
invertidos por error de transcripción y se corrigieron con su confirmación.

| Tarea | Modo | Minutos | Iteraciones con la IA | Compuertas al primer intento | Defectos en la revisión | ¿Comprende todo? |
|---|---|---|---|---|---|---|
| T-A `reportes_por_gravedad` | Con IA | **2** | 1 | **7/7** | 0 | Sí |
| T-B `zonas_sin_foto` | Sin IA | **16** | 0 | 6/7 | 1 | Sí |

**Resultado y comparación con la evidencia.**
- Con IA, la tarea tomó 2 minutos contra 16 (unas 8 veces menos), pasó todas las compuertas al primer intento y no tuvo defectos en la revisión. Sin IA, una compuerta falló la primera vez y la revisión encontró 1 defecto.
- Además, la revisión del PR encontró después un import duplicado (F811) en las pruebas de T-B que ninguna compuerta había visto (IA-4 de [revision-pr.md](revision-pr.md)).
- **Frente a DORA 2025** (90 % de adopción, más del 80 % percibe ganancias), el resultado coincide con la percepción mayoritaria.
- **Frente a METR 2025,** donde desarrolladores experimentados tardaron un 19 % **más** con IA creyendo ir más rápido, el resultado es el contrario. Pero las condiciones son muy distintas:
  - aquí, una tarea mínima, totalmente especificada y con todo el contexto preparado de antemano (AGENTS.md, el patrón de `/implementar-tarea` y criterios exactos);
  - en METR, tareas reales en repositorios maduros que los participantes conocían mejor que la IA.
- Esto calza con la conclusión de DORA: la IA **amplifica** lo que el equipo ya preparó.

**Limitaciones (por qué no se puede generalizar).**
- **Muestra:** una persona y una tarea por condición.
- **Las tareas no son idénticas:** T-B tiene filtro y orden.
- **Efecto de aprendizaje:** T-B se hizo después de T-A, ya conociendo el módulo y sus pruebas; esto debería favorecer a T-B y aun así fue más lenta.
- **Lo que no midieron los 2 minutos de T-A:** el trabajo previo que la hace posible (AGENTS.md, el comando, la especificación de la tarea) ni la revisión del PR.
- **Cronometraje:** lo hizo la propia persona y no hubo grupo de control.

**Conclusión:** con tareas pequeñas y bien especificadas, la IA ahorró tiempo sin perder calidad. Hay que repetir la medición con tareas reales del backlog antes de usar esa cifra para planificar.
