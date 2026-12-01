- Host: mcp 0.1.0.
- Mensajes JSON-RPC: **7** (5024 bytes: 355 del host y 4669 del servidor), en 0.715 s de conexión.
- Errores: 0 de herramienta (isError) y 0 de JSON-RPC.

| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |
|---|---|---|---|
| initialize | 1 | 707.6 | 707.6 |
| tools/list | 1 | 2.3 | 2.3 |
| tools/call | 1 | 2.2 | 2.2 |

Catálogo: 4 herramientas. La respuesta de `tools/list` ocupa 3639 caracteres (≈ 910 tokens); lo que el host entrega al modelo (nombre, descripción e inputSchema) ocupa 2017 caracteres, **≈ 504 tokens en cada llamada al modelo**.

| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |
|---|---|---|---|
| reportes_por_zona | 856 | 135 | 58 |
| prioridades | 1261 | 120 | 50 |
| ejecutar_pruebas | 315 | 52 | 18 |
| crear_reporte_prueba | 1199 | 197 | 64 |
