- Host: Claude Code 2.1.333.
- Mensajes JSON-RPC: **31** (27191 bytes: 8951 del host y 18240 del servidor), en 417.221 s de conexión.
- Errores: 1 de herramienta (isError) y 0 de JSON-RPC.

| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |
|---|---|---|---|
| server/discover | 2 | 802.9 | 1604.1 |
| prompts/list | 1 | 2.8 | 2.8 |
| resources/list | 1 | 2.9 | 2.9 |
| tools/list | 1 | 5.5 | 5.5 |
| tools/call | 8 | 7.2 | 19.0 |
| prompts/get | 1 | 5.4 | 5.4 |

Catálogo: 4 herramientas. La respuesta de `tools/list` ocupa 4301 caracteres (≈ 1075 tokens); lo que el host entrega al modelo (nombre, descripción e inputSchema) ocupa 2519 caracteres, **≈ 630 tokens en cada llamada al modelo**.

| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |
|---|---|---|---|
| reportes_por_zona | 969 | 164 | 94 |
| prioridades | 1461 | 170 | 100 |
| ejecutar_pruebas | 546 | 70 | 35 |
| crear_reporte_prueba | 1317 | 226 | 106 |
