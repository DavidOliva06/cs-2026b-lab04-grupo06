- Host: mcp 0.1.0.
- Mensajes JSON-RPC: **6** (5780 bytes: 771 del host y 5009 del servidor), en 0.784 s de conexión.
- Errores: 0 de herramienta (isError) y 0 de JSON-RPC.

| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |
|---|---|---|---|
| server/discover | 1 | 770.0 | 770.0 |
| tools/list | 1 | 2.8 | 2.8 |
| tools/call | 1 | 4.4 | 4.4 |

Catálogo: 4 herramientas. La respuesta de `tools/list` ocupa 3639 caracteres (≈ 910 tokens); lo que el host entrega al modelo (nombre, descripción e inputSchema) ocupa 2017 caracteres, **≈ 504 tokens en cada llamada al modelo**.

| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |
|---|---|---|---|
| reportes_por_zona | 856 | 135 | 58 |
| prioridades | 1261 | 120 | 50 |
| ejecutar_pruebas | 315 | 52 | 18 |
| crear_reporte_prueba | 1199 | 197 | 64 |
