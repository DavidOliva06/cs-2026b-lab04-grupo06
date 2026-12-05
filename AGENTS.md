# AGENTS.md — SismoReporta AQP (reglas para asistentes y agentes de código)

## Contexto
- Proyecto del curso Construcción de Software (EPIS-UNSA): reportes ciudadanos de daños tras un sismo en Arequipa.
- **Monolito modular en Python** (ADR-001). El código vive en `src/modulo/`:
  - flujo de reportes HU-01, en capas (ADR-005): `entrada` > `servicio`/`observadores` > `fabrica` > `adaptadores`/`decoradores` > `puertos`/`estados`/`eventos` > `modelo`;
  - `priorizacion.py`: puntaje de zonas (RF-03), pesos por gravedad y un voto por dispositivo (T11, ADR-008);
  - `ia/`: clasificador de daños aislado (ADR-001: la ingesta nunca llama a la IA).
- `externos` son servicios simulados (IndexedDB, HTTP, PostgreSQL, LLM): no se tocan.
- `agentes/` y `agentes/mcp/` son los Labs 10 y 11: no se modifican salvo que la tarea lo pida.
- Cada historia nueva tiene `specs/<hu>/spec.md`, `plan.md` y `tasks.md`: **léelos antes de escribir código**.

## Cómo ejecutar
- Pruebas: `python -m pytest -q` (pytest.ini ya agrega `src` y `src/modulo` al path).
- Compuertas: `python calidad/verificar.py <modulo> [archivo_de_pruebas ...]`, por ejemplo
  `python calidad/verificar.py modulo.priorizacion tests/test_issue_03.py`.

## Forma de trabajo
1. **Una tarea de tasks.md a la vez.** Primero la prueba (debe fallar: ROJO), luego el código mínimo para que pase (VERDE).
2. **Reutiliza antes de crear.** Reglas que ya existen y no se reimplementan:
   - pesos y puntaje por gravedad: `modulo.priorizacion` (`PESOS`, `peso`, `puntajes`);
   - región válida: `ubicacion_en_arequipa` y sus constantes (ISSUE-01);
   - niveles de gravedad: `modulo.ia.puerto.GRAVEDADES`;
   - deduplicación por id: la regla de `guardar_si_no_existe` (ISSUE-02); un voto por dispositivo (T11).
3. Respeta los contratos de `.importlinter` (ADR-001 y ADR-005): un módulo de dominio no importa adaptadores, externos ni `modulo.ia`.
4. Funciones puras siempre que se pueda; la hora actual se recibe como parámetro (nada de `datetime.now()` dentro de la regla).
5. Termina cada tarea con: archivos cambiados, por qué, salida de las compuertas y dudas para el humano.
6. Un commit por tarea, con el mensaje `T<n>: <qué>` y la línea final `Asistencia-IA: <herramienta y modo>` (ADR-012).

## Compuertas de calidad (todas deben pasar)
`python calidad/verificar.py <modulo> <pruebas>`: pruebas, cobertura ≥ 85 %, ruff (módulo y pruebas), bandit, radon (máximo B),
dependencias aprobadas, secretos y contratos de arquitectura (import-linter).

## Prohibido
- Agregar dependencias que no estén en `calidad/dependencias_aprobadas.txt`.
- Modificar pruebas existentes para que pasen (en especial `tests/test_issue_*.py` y `tests/test_fitness.py`).
- Usar `shell=True`, `eval`, `exec` o `pickle` con datos externos; armar SQL o rutas con datos del usuario.
- Incluir claves, tokens o datos personales reales (DNI, nombres, teléfonos) en código, pruebas o prompts: los datos son ficticios.
- Declarar "segura" o "habitable" una construcción: solo lo decide un evaluador en sitio.
