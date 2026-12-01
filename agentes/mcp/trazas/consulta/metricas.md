- Host: agente-lab10 1.1.
- Mensajes JSON-RPC: **12** (12672 bytes: 1977 del host y 10695 del servidor), en 245.177 s de conexión.
- Errores: 0 de herramienta (isError) y 0 de JSON-RPC.

| Método | Llamadas | Latencia promedio (ms) | Máxima (ms) |
|---|---|---|---|
| server/discover | 1 | 1656.5 | 1656.5 |
| tools/list | 1 | 4.5 | 4.5 |
| tools/call | 4 | 12.0 | 30.2 |

Catálogo: 4 herramientas. La respuesta de `tools/list` ocupa 4301 caracteres (≈ 1075 tokens); lo que el host entrega al modelo (nombre, descripción e inputSchema) ocupa 2519 caracteres, **≈ 630 tokens en cada llamada al modelo**.

| Herramienta | Caracteres en tools/list | Tokens para el modelo (≈) | Tokens de la descripción (≈) |
|---|---|---|---|
| reportes_por_zona | 969 | 164 | 94 |
| prioridades | 1461 | 170 | 100 |
| ejecutar_pruebas | 546 | 70 | 35 |
| crear_reporte_prueba | 1317 | 226 | 106 |
