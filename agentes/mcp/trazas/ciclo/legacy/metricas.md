- Host: mcp 0.1.0.
- Mensajes JSON-RPC: **7** (5063 bytes: 355 del host y 4708 del servidor), en 0.589 s de conexión.
- Errores: 0 de herramienta (isError) y 0 de JSON-RPC.

| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |
|---|---|---|---|
| initialize | 1 | 582.8 | 582.8 |
| tools/list | 1 | 1.9 | 1.9 |
| tools/call | 1 | 1.6 | 1.6 |

Catálogo: 4 herramientas. La respuesta de `tools/list` ocupa 3678 caracteres (≈ 920 tokens); lo que el host entrega al modelo (nombre, descripción e inputSchema) ocupa 2056 caracteres, **≈ 514 tokens en cada llamada al modelo**.

| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |
|---|---|---|---|
| reportes_por_zona | 869 | 138 | 61 |
| prioridades | 1287 | 126 | 57 |
| ejecutar_pruebas | 315 | 52 | 18 |
| crear_reporte_prueba | 1199 | 197 | 64 |
