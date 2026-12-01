- Host: mcp 0.1.0.
- Mensajes JSON-RPC: **6** (5819 bytes: 771 del host y 5048 del servidor), en 0.566 s de conexión.
- Errores: 0 de herramienta (isError) y 0 de JSON-RPC.

| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |
|---|---|---|---|
| server/discover | 1 | 558.1 | 558.1 |
| tools/list | 1 | 2.2 | 2.2 |
| tools/call | 1 | 2.4 | 2.4 |

Catálogo: 4 herramientas. La respuesta de `tools/list` ocupa 3678 caracteres (≈ 920 tokens); lo que el host entrega al modelo (nombre, descripción e inputSchema) ocupa 2056 caracteres, **≈ 514 tokens en cada llamada al modelo**.

| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |
|---|---|---|---|
| reportes_por_zona | 869 | 138 | 61 |
| prioridades | 1287 | 126 | 57 |
| ejecutar_pruebas | 315 | 52 | 18 |
| crear_reporte_prueba | 1199 | 197 | 64 |
