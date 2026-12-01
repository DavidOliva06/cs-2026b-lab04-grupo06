# Análisis del protocolo (Lab 11, E6)

**De dónde salen los datos:**
- **El tráfico:** lo capturó el espía de stdio (`cliente/espia.py`), que reenvía cada línea JSON-RPC sin cambiarla y la guarda con la hora y el sentido.
- **El diagrama y las métricas:** los genera `cliente/traza_mcp.py` a partir de esa captura.

```
python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/consulta/mcp_trafico.jsonl
```

**Tokens:** se estiman como caracteres / 4, porque el valor exacto depende del tokenizador. Lo que importa aquí es comparar versiones medidas con la misma regla.

| Traza | Cliente (host) | Qué hizo | Carpeta |
|---|---|---|---|
| `consulta` | Agente del Lab 10 con `ModeloInteractivo` (Claude Opus 5.5 en Claude.ai) | E4: la consulta del simulacro con el catálogo original | [trazas/consulta](trazas/consulta) |
| `optimizado` | El mismo agente | E6: la misma consulta con el catálogo optimizado, más el error provocado de E4 | [trazas/optimizado](trazas/optimizado) |
| `host` | Claude Code 2.1.333 (Opus 5.5) | E5: las 5 consultas en lenguaje natural | [trazas/host](trazas/host) |
| `ciclo/actual` y `ciclo/legacy` | Cliente del SDK en modo actual y antiguo | Tabla 9: la misma consulta con los dos ciclos de vida | [trazas/ciclo](trazas/ciclo) |

## 1. Diagrama de secuencia generado de la traza (E4)

![Secuencia de la consulta del agente vía MCP](trazas/consulta/secuencia.png)

Fuente Mermaid: [trazas/consulta/secuencia.mmd](trazas/consulta/secuencia.mmd).
- **Las aprobaciones humanas:** ocurren en el host y no viajan por el protocolo. `traza_mcp.py` las toma de la traza del agente (`agente.jsonl`) y las agrega como notas.
- **Los demás diagramas:**
  - [optimizado](trazas/optimizado/secuencia.png), con el error de herramienta y su corrección;
  - [host](trazas/host/secuencia.png), Claude Code;
  - [ciclo actual](trazas/ciclo/actual/secuencia.png) y [ciclo antiguo](trazas/ciclo/legacy/secuencia.png).

**Lectura:**
1. **No hay `initialize`.** El primer mensaje es `server/discover`, y cada petición lleva en `_meta` la versión (`2026-07-28`), el `clientInfo` y las capacidades. El servidor no guarda estado entre peticiones.
2. **El catálogo se descubre una vez.** `tools/list` llega al inicio y el adaptador arma con él el catálogo del agente: el agente no tiene escritas las herramientas.
3. **Toda la consulta son 4 llamadas** (`tools/call`): `prioridades`, `reportes_por_zona`, `crear_reporte_prueba` (después de la aprobación humana) y `prioridades` con `incluir_pruebas=true`.
4. **El resultado estructurado viaja dos veces.** Las respuestas de `prioridades` y `reportes_por_zona` llevan el `structuredContent` y la misma información como texto, en `content`.

## 2. Métricas

| Métrica | E4, catálogo original | E6, catálogo optimizado | E5, Claude Code |
|---|---|---|---|
| Mensajes JSON-RPC | 12 | 14 | 31 |
| Bytes (host → servidor / servidor → host) | 12 672 (1 977 / 10 695) | 13 072 (2 453 / 10 619) | 27 191 (8 951 / 18 240) |
| `server/discover` (arranque del servidor) | 1 657 ms | 1 609 ms | 1 604 ms la primera vez, 1,8 ms la segunda |
| `tools/list` | 4,5 ms | 4,6 ms | 5,5 ms |
| `tools/call`: llamadas, promedio y máximo | 4; 12,0 ms; 30,2 ms | 5; 12,6 ms; 25,4 ms | 8; 7,2 ms; 19,0 ms |
| Otros métodos | — | — | `prompts/list` 2,8 ms, `resources/list` 2,9 ms, `prompts/get` 5,4 ms y una suscripción `subscriptions/listen` |
| Herramientas llamadas | prioridades 2, reportes_por_zona 1, crear_reporte_prueba 1 | prioridades 2, reportes_por_zona 1, crear_reporte_prueba 2 | reportes_por_zona 6, prioridades 1, crear_reporte_prueba 1 |
| Errores de herramienta (`isError`) | 0 | 1, provocado y corregido en el paso siguiente | 1 (Miraflores, consulta 5) |
| Errores de JSON-RPC | 0 | 0 | 0 (*) |
| Catálogo que el host entrega al modelo (nombre, descripción e inputSchema) | 2 519 caracteres, **≈ 630 tokens** | 2 030 caracteres, **≈ 508 tokens** | ≈ 630 tokens (catálogo original) |
| Respuesta completa de `tools/list` (con `outputSchema` y anotaciones) | 4 301 caracteres, ≈ 1 075 tokens | 3 652 caracteres, ≈ 913 tokens | ≈ 1 075 tokens |

(*) Al cerrar Claude Code, el servidor responde a la suscripción abierta con `-32000 Connection closed`. No es una falla: es el fin de la sesión. `traza_mcp.py` la cuenta aparte y no le calcula latencia, porque duró toda la sesión (417 s).

**Lectura:**
- **Lo caro es arrancar el servidor**, alrededor de 1,6 s en Windows: Python importa el SDK y el dominio. Después, cada llamada tarda 2 a 30 ms por stdio. El tiempo que espera la persona viene del modelo (la consulta de E4 tomó 245 s de conexión, casi todo copiando y pegando), no del protocolo.
- **El costo que se repite es el catálogo**, unos 630 tokens en **cada** llamada al modelo. La consulta de E4 hizo 5 llamadas al modelo, así que el catálogo ocupó unos 3 150 tokens de contexto. Es la cifra que optimiza la sección 4.
- **El servidor envía cerca de 5 veces más bytes que el host,** sobre todo por el catálogo (4,3 KB) y porque los resultados estructurados viajan dos veces, como `structuredContent` y como texto.

## 3. Ciclo de vida actual frente al antiguo (Tabla 9)

Se usó `cliente/comparar_ciclo.py`: la misma consulta (`tools/list` y `prioridades(limite=1)`) con el cliente del SDK en modo `auto` y en modo `legacy`, ambos detrás del espía.

| | Actual (2026-07-28) | Antiguo (`mode="legacy"`, 2025-11-25) |
|---|---|---|
| Secuencia | `server/discover` → `tools/list` → `tools/call` | `initialize` → `notifications/initialized` → `tools/list` → `tools/call` |
| Mensajes | 6 | 7 |
| Bytes del host | 771 | 355 |
| Estado | Ninguno: cada petición lleva la versión, el `clientInfo` y las capacidades en `_meta` | Sesión: se negocian una vez en `initialize` y el servidor las recuerda |

**Lectura:**
- **El mismo servidor atiende a los dos sin cambios.** El MCP Inspector 2.16 también usó el ciclo antiguo (inspector.md).
- **El ciclo actual ahorra un mensaje pero envía más bytes por petición:** 771 frente a 355 en el host, porque repite el `_meta`.
- **A cambio, ninguna petición depende de una anterior.** Con Streamable HTTP, cualquier réplica del servidor podría atender cualquier petición (ADR-011).
- **Claude Code usa además dos cosas del ciclo nuevo:**
  - una sonda `server/discover` antes de la definitiva;
  - `subscriptions/listen`, para enterarse si cambian las herramientas, los prompts o los recursos.

## 4. Optimización del catálogo (E6)

**Diagnóstico.** En la traza de E4, cada herramienta ocupa:

| Herramienta | Descripción | inputSchema | outputSchema | Para el modelo (≈ tokens) |
|---|---|---|---|---|
| reportes_por_zona | 383 caracteres | 208 | 201 | 164 |
| prioridades | 405 | 217 | 666 | 170 |
| ejecutar_pruebas | 145 | 74 | 142 | 70 |
| crear_reporte_prueba | 430 | 409 | 243 | 226 |

- **Las descripciones son el 53 % de lo que ve el modelo** (≈ 335 de 630 tokens). Repetían cosas que el esquema ya dice y detalles internos, como la ruta `datos/reportes_prueba/RP-NN.json`, que no le sirven al modelo para decidir (inspector.md, captura 1).
- **El `outputSchema` no llega al modelo,** pero sí ocupa la respuesta de `tools/list`. `ejecutar_pruebas` publicaba uno para una sola línea de texto.

**Cambios** (commit "E6: catálogo optimizado"):
1. **Descripciones más breves y directas.** Dicen qué hace la herramienta, los valores válidos y el formato, sin repetir el esquema ni nombrar rutas internas.
2. **La escritura aclara que las coordenadas son "grados decimales negativos".** Era la causa de error más probable con coordenadas S/O.
3. **`ejecutar_pruebas` sin `outputSchema`** (`structured_output=False`).

**Efecto medido:**

| Medida | Original (E4) | Optimizado (E6) | Cambio |
|---|---|---|---|
| Tokens de las 4 descripciones | ≈ 335 | ≈ 193 | **−42 %** |
| Catálogo que ve el modelo, por llamada | ≈ 630 tokens | ≈ 508 tokens | **−19 %** (≈ 122 tokens por llamada) |
| Respuesta de `tools/list` | 4 301 caracteres | 3 652 caracteres | −15 % |
| Primer mensaje del agente (catálogo, reglas y consulta), sin la nota del error provocado | 3 892 caracteres | 3 412 caracteres | −12 % |
| ¿Eligió bien las herramientas? | prioridades → reportes_por_zona → crear_reporte_prueba → prioridades | **La misma secuencia**, más 1 reintento por el error provocado | Sin cambios en la elección |
| Pasos / contexto final | 5 / 10 246 caracteres | 6 / 12 417 caracteres | +1 paso por el error provocado y una respuesta final más larga |
| Respuestas rechazadas por el contrato | 0 | 0 | — |

**Conclusión:**
- El catálogo optimizado cuesta un **19 % menos** en cada llamada al modelo, y el agente **siguió eligiendo bien**: la misma secuencia de herramientas y el mismo resultado (Cercado pasa de 15 a 16).
- Con la mayoría de los parámetros ya cubiertos por el esquema, el resto del costo es el `inputSchema` que genera el SDK, con un `title` automático por parámetro. Reducirlo más exigiría quitar herramientas.

**Efecto no buscado, detectado por el propio agente:**
- La versión breve decía "un reporte sin foto **suma** 1". En su respuesta final, el agente advirtió que eso "puede leerse como gravedad + 1". Los números de la herramienta mostraban que vale 1 en lugar de su peso.
- La versión original decía "aporta **solo** 1", y no tenía ese problema.
- **Corrección:** ahora dice "vale 1, sea cual sea su gravedad", con +6 tokens (≈ 514 en total).
- **La lección:** acortar una descripción puede quitarle precisión. Por eso cada optimización se mide con una ejecución real y no solo contando tokens.
