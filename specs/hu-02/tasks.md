# Tareas HU-02: cola de atención

Una tarea por commit, en orden. Mensaje: `T<n>: <qué>` y la línea final `Asistencia-IA: <herramienta y modo>` (ADR-012).
Cada tarea termina con: archivos cambiados, por qué, salida de las compuertas y dudas para el humano.

## T1: Pruebas de los escenarios (ROJO)
- Crear `tests/test_hu_02.py` con una prueba por escenario de `spec.md` (11 escenarios; el de "fuera de Arequipa"
  con `parametrize` de 6 ejemplos) y las pruebas `set(PESOS) == set(GRAVEDADES)` y `PESOS["colapso"] > PESOS["grave"]`.
- Hecho cuando: `python -m pytest -q tests/test_hu_02.py` falla por `ModuleNotFoundError: modulo.cola_atencion`
  y el resto de la suite sigue verde.
- Commit: `T1: pruebas de los escenarios de la HU-02 (fallan)`.

## T2: Cola jerárquica y sección "Por revisar"
- Crear `src/modulo/cola_atencion.py` con `ReporteEnCola`, `EntradaCola`, `ColaAtencion`, `SIN_CLASIFICAR`,
  `requiere_revision`, `clave_de_orden` y `cola_de_atencion(reportes, ahora, inicio_evento)` (todavía sin dedup ni
  región, y con la espera contada desde `recibido_en`), reutilizando `peso`.
- Pasan: "a igual gravedad", "la espera no hace pasar", "empate por id", "mismo dispositivo", "sin foto no se
  adelanta" y "sin clasificar va a Por revisar".
- Compuertas: `python calidad/verificar.py modulo.cola_atencion tests/test_hu_02.py` (la de pruebas aún falla por
  los escenarios de T3 a T7; el resto debe pasar).
- Commit: `T2: cola de atención jerárquica con sección por revisar`.

## T3: Antigüedad acotada entre el sismo y la recepción
- Agregar `inicio_espera` (`min(max(creado_en, inicio_evento), recibido_en)`, o `recibido_en` si no hay `creado_en`)
  y usarla en `clave_de_orden` y en `minutos_en_espera`.
- Pasan: "un reporte creado sin señal conserva el tiempo que esperó" y "un reloj manipulado no da ventaja".
- Compuertas: `python calidad/verificar.py modulo.cola_atencion tests/test_hu_02.py`.
- Commit: `T3: la espera cuenta desde la creación en el celular, acotada al sismo y a la recepción`.

## T4: Colapso pesa 8 (cambio de RF-03)
- `PESOS["colapso"] = 8` en `src/modulo/priorizacion.py` y su docstring; actualizar el supuesto de
  `docs/architecture/add/iteracion-3.md` (fila "Puntaje de una zona") con la fecha y el motivo.
- Pasan: "colapso antes que grave" y `PESOS["colapso"] > PESOS["grave"]`. Siguen verdes `tests/test_issue_03.py`
  y `agentes/mcp/pruebas/`.
- Compuertas: `python calidad/verificar.py modulo.priorizacion tests/test_issue_03.py tests/test_hu_02.py`
  y `python -m pytest -q`.
- Duda a reportar: textos "colapso 4" en `agentes/` que no se tocan sin permiso.
- Commit: `T4: colapso pesa 8 para que vaya antes que grave (RF-03)`.

## T5: Reportes duplicados
- Agregar `sin_duplicados` (se queda la recepción más antigua de cada id) y usarla en `cola_de_atencion`.
- Pasa: "un reporte reenviado aparece una sola vez y conserva su antigüedad".
- Compuertas: `python calidad/verificar.py modulo.cola_atencion tests/test_hu_02.py`.
- Commit: `T5: la cola descarta reportes duplicados por id`.

## T6: Mover la regla de región a `modelo.py` (refactor, sin cambio de comportamiento)
- Mover `ubicacion_en_arequipa` y `LATITUD_MIN/MAX_AREQUIPA`, `LONGITUD_MIN/MAX_AREQUIPA` de `entrada.py` a
  `modelo.py`; `entrada.py` las importa desde `.modelo` y las sigue exponiendo con el mismo nombre.
- No se toca ninguna prueba. Hecho cuando pasan `tests/test_issue_01.py`, `agentes/mcp/pruebas/` y la suite completa.
- Compuertas: `python calidad/verificar.py modulo.modelo` y `python -m pytest -q`.
- Commit: `T6: ubicacion_en_arequipa pasa a modelo.py para que el dominio la reutilice`.

## T7: Sección "Fuera de Arequipa"
- Agregar `separar_por_region` (usa `ubicacion_en_arequipa` desde `.modelo`), aplicarla después de `sin_duplicados`
  y llenar `ColaAtencion.fuera_de_region`.
- Pasan: los 6 ejemplos de "fuera de Arequipa". Toda `tests/test_hu_02.py` en verde.
- Compuertas: `python calidad/verificar.py modulo.cola_atencion tests/test_hu_02.py` (7/7).
- Commit: `T7: los reportes fuera de Arequipa se muestran aparte y no entran a la cola`.

## T8: Contrato de dependencias de la cola
- Agregar el contrato `hu02-cola-dominio-puro` de `plan.md` a `.importlinter`.
- Hecho cuando `lint-imports` muestra todos los contratos KEPT (incluido el nuevo) y `python -m pytest -q` sigue verde.
- Commit: `T8: contrato de import-linter para la cola de atención (ADR-001, ADR-005)`.

## Correcciones de la revisión del PR (E4, docs/lab12/revision-pr.md)

Hechas por el asistente de la revisión (Claude, sesión de revisión) con la decisión de la persona revisora.

## T9: Un colapso sin foto va a "Por revisar" (IA-3)
- Cambiar el escenario de seguridad "sin foto" de `spec.md` y su prueba (rojo); después, `requiere_revision`.
- Commits: `T9: un colapso sin foto se revisa primero (spec y prueba, rojo)` y `T9: requiere_revision incluye el colapso sin foto`.

## T10: Fechas sin zona horaria se rechazan (IA-2)
- Escenario y prueba nuevos (rojo); después, la validación en `cola_de_atencion`.
- Commits: `T10: fechas sin zona horaria (spec y prueba, rojo)` y `T10: cola_de_atencion rechaza fechas sin zona horaria`.
