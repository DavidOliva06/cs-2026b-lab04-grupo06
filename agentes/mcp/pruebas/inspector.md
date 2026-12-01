# Evidencias de MCP Inspector (Lab 11, E3)

**Cómo se abrió:**

```
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/sismoreporta_mcp.py
```

- **Versión:** MCP Inspector 2.16.0, transporte STDIO, el 25/11/2026.
- **Protocolo:** el Inspector se conectó con el ciclo de vida **antiguo** (`initialize` con la versión 2025-11-25, etiqueta LEGACY en su panel de mensajes). El mismo servidor atiende sin cambios al cliente actual del SDK (protocolo 2026-07-28, sin `initialize`; ver `cliente/explorar.py` y `protocolo.md`). Es la compatibilidad de la Tabla 9 de la guía.
- **Lo que se verificó** (Paso 5 de la guía):
  1. que cada descripción se entienda sin leer el código;
  2. que un argumento inválido devuelva un error útil;
  3. que el recurso plantilla `sismoreporta://adr/{numero}` acepte `001` y rechace `../../secretos`.

## Captura 1: el catálogo

| La herramienta de escritura | Una herramienta de lectura |
|---|---|
| ![crear_reporte_prueba en el Inspector](capturas/cap1a-escritura.png) | ![prioridades en el Inspector](capturas/cap1b-lectura.png) |

**Qué muestra:**
- Las **4 herramientas**, con su título y su nombre.
- El detalle de `crear_reporte_prueba` y el de `prioridades`. El formulario se genera solo, a partir del `inputSchema`: los parámetros obligatorios llevan `*`, y `latitud` y `longitud` aparecen como campos numéricos.

**Lectura:**
- **Las descripciones se entienden sin leer el código.** Cada una dice qué hace la herramienta, los valores válidos y el formato de cada parámetro (por ejemplo, el rango de latitud y longitud de Arequipa) y qué devuelve. Es el texto del docstring, el mismo que leerá el modelo.
- **La escritura se distingue de la lectura.** `prioridades` lleva la etiqueta **READ-ONLY**, que el Inspector toma de la anotación `readOnlyHint: true`. `crear_reporte_prueba` no la lleva: es la única herramienta sin esa etiqueta.
- En la respuesta de `tools/list` (panel Protocol), `crear_reporte_prueba` declara `readOnlyHint: false`, `destructiveHint: false`, `idempotentHint: false` y `openWorldHint: false`.
- **Mejora anotada:** la descripción de la escritura nombra la ruta `datos/reportes_prueba/RP-NN.json`. Esa ruta es un detalle interno, y el modelo no la necesita para decidir. Se considera en la optimización de E6.

## Captura 2: una llamada correcta

![prioridades con limite 3: resultado y salida estructurada](capturas/cap2-correcta.png)

**Qué muestra:** `prioridades` con `limite = 3` e `incluir_pruebas` sin marcar.
- La respuesta llegó en **71 ms**.
- El panel Results muestra el contenido de texto y, debajo, **Structured Output**, que es el `structuredContent` validado contra el `outputSchema` que publica el tipo `Prioridades` (TypedDict).

**Lectura:**
- El ranking coincide con la regla del dominio (RF-03, T11 y RI-02): Cercado 15, Paucarpata 13 y Cayma 8. Lo comprueba también la prueba `test_prioridades_usa_la_regla_del_dominio_sin_duplicarla`.
- Cada zona trae `reportes` y `sin_foto`. Así un host puede explicar por qué una zona pesa menos sin interpretar texto.

## Captura 3: una llamada con error

![reportes_por_zona con una zona que no existe](capturas/cap3-error.png)

**Qué muestra:** `reportes_por_zona` con `zona = "Miraflores"`, que no es un distrito del simulacro.
- El Inspector marca la ejecución como **ERROR** (Tool Error) en 43 ms.

**Lectura:**
- **Es un error de herramienta, no de protocolo.** El servidor lanzó `ToolError`, que viaja como un resultado normal con `isError: true`. La conexión sigue viva y el Inspector puede seguir llamando.
- **El mensaje dice cómo corregirlo:** enumera los valores válidos (`Cercado, Yanahuara, Cayma, Paucarpata, Mariano Melgar, Socabaya`). Un modelo que reciba esta observación puede repetir la llamada con una zona válida en el paso siguiente, sin ayuda humana.
- Si el error fuera de JSON-RPC (por ejemplo, un método inexistente), el host lo trataría como una falla de la conexión y el modelo no vería el mensaje.

## Captura adicional: el recurso plantilla rechaza rutas

| `sismoreporta://adr/001` | `sismoreporta://adr/../../secretos` |
|---|---|
| ![ADR-001 leído por el recurso plantilla](capturas/cap4a-adr001.png) | ![Read Error al pedir ../../secretos](capturas/cap4b-secretos.png) |

**Lectura:**
- **Con `001`,** el Inspector completa la plantilla y muestra el ADR-001.
- **Con `../../secretos`,** el Inspector codifica las barras (`..%2F..%2Fsecretos`) y el servidor responde **Read Error: Unknown resource**. La función `adr()` ni siquiera se ejecuta: el SDK (`ResourceSecurity`, que rechaza rutas con `..`) descarta la URI antes.
- **Hay una segunda capa:** la propia función solo acepta 3 dígitos y un ADR que exista. Por ejemplo, `sismoreporta://adr/abc` devuelve "Use un número de 3 dígitos".
- La prueba `test_recurso_plantilla_adr_acepta_un_numero_y_rechaza_rutas` fija las dos capas.

## Lista del checkpoint

- [x] **Las pruebas pasan sin LLM ni red:** las 16 pruebas de contrato (`python -m pytest -q agentes/mcp/pruebas/test_servidor_mcp.py`) pasan; el cliente se conecta al servidor en el mismo proceso. Con las del adaptador y del auditor (E4 y E7) son 35.
- [x] **Cada descripción se entiende sin leer el código** (captura 1).
- [x] **La escritura está anotada** (captura 1 y `test_minimo_privilegio_una_sola_herramienta_de_escritura`).
