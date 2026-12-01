- Host: agente-lab10 1.1.
- Mensajes JSON-RPC: **14** (13072 bytes: 2453 del host y 10619 del servidor), en 201.779 s de conexión.
- Errores: 1 de herramienta (isError) y 0 de JSON-RPC.

| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |
|---|---|---|---|
| server/discover | 1 | 1608.5 | 1608.5 |
| tools/list | 1 | 4.6 | 4.6 |
| tools/call | 5 | 12.6 | 25.4 |

Catálogo: 4 herramientas. La respuesta de `tools/list` ocupa 3652 caracteres (≈ 913 tokens); lo que el host entrega al modelo (nombre, descripción e inputSchema) ocupa 2030 caracteres, **≈ 508 tokens en cada llamada al modelo**.

| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |
|---|---|---|---|
| reportes_por_zona | 869 | 138 | 61 |
| prioridades | 1261 | 120 | 50 |
| ejecutar_pruebas | 315 | 52 | 18 |
| crear_reporte_prueba | 1199 | 197 | 64 |
