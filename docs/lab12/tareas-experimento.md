# Tareas del mini experimento (Lab 12, E6)

Dos tareas de tamaño parecido sobre el mismo módulo nuevo, `src/modulo/indicadores.py`, que resume los reportes
clasificados del simulacro. Laboratorio individual: la misma persona hace **T-A con IA** (Claude Code, modo agente,
con AGENTS.md y `/implementar-tarea`) y **T-B sin IA** (sin asistente, ni autocompletado de IA). Cada tarea incluye
sus pruebas (primero en rojo) y termina cuando `python calidad/verificar.py modulo.indicadores tests/test_indicadores.py`
da 7/7. Se mide desde que se empieza a escribir la prueba hasta las compuertas en verde.

Datos de entrada: `list[ReporteClasificado]` de `modulo.priorizacion` (zona, dispositivo, gravedad, tiene_foto).

## T-A — `reportes_por_gravedad(reportes) -> dict[str, int]`
- Cuenta los reportes por nivel de gravedad, con las claves en el orden de `GRAVEDADES` (`modulo.ia.puerto`) y al final
  `"sin_clasificar"` (gravedad `None`).
- Todos los niveles aparecen, aunque tengan 0.
- Una gravedad que no está en `GRAVEDADES` lanza `ValueError` con el valor recibido.
- Pruebas mínimas: lista vacía (todo en 0), conteo normal, `None` como sin clasificar, gravedad inválida.

## T-B — `zonas_sin_foto(reportes, minimo=1) -> list[tuple[str, int]]`
- Devuelve `(zona, cantidad de reportes sin foto)` de las zonas con al menos `minimo` reportes sin foto.
- Orden: de mayor a menor cantidad; empate por nombre de zona.
- `minimo` menor que 1 lanza `ValueError`.
- Pruebas mínimas: lista vacía, orden con empate, filtro por `minimo`, `minimo` inválido.

## Qué registrar en calidad/experimento.csv (una fila por tarea)
minutos, iteraciones con la IA (prompts enviados; 0 sin IA), compuertas aprobadas en el primer intento (de 7, la
primera vez que se ejecuta verificar.py), defectos encontrados en la revisión del diff y si comprendes todo el código.
