# Uso del servidor en un host real (Lab 11, E5)

**El host:**
- **Claude Code 2.1.333** con **Claude Opus 5.5** (esfuerzo alto, plan Pro), en Windows, el 01/12/2026.
- **Modo de permisos `default`** (`claude --permission-mode default`). El modo automático, que es el predeterminado, podía ejecutar la escritura sin preguntar, y E5 necesitaba ver la aprobación.

**La configuración:** [`.mcp.json`](../../.mcp.json), en la raíz del repositorio.
- Lanza el servidor a través del espía de stdio, así que todo el tráfico de la sesión quedó en [trazas/host/mcp_trafico.jsonl](trazas/host/mcp_trafico.jsonl).
- No tiene claves ni variables de entorno.

```json
{
  "mcpServers": {
    "sismoreporta": {
      "type": "stdio",
      "command": "python",
      "args": ["agentes/mcp/cliente/espia.py", "--traza", "agentes/mcp/trazas/host/mcp_trafico.jsonl",
               "--", "python", "agentes/mcp/servidor_mcp/sismoreporta_mcp.py"]
    }
  }
}
```

> **Nota (Lab 12):** desde el 05/12/2026 `.mcp.json` escribe la traza en `agentes/mcp/trazas/host-ultima/`, que no se versiona: cada sesión de Claude Code en el repositorio reescribía esta evidencia. La configuración de arriba es la que se usó en E5.

**Al abrir el proyecto:**
- Claude Code pidió confiar en el servidor `sismoreporta` de `.mcp.json`.
- `/mcp` lo mostró conectado, con 4 herramientas.
- La traza muestra que el host usa el **protocolo 2026-07-28**: `server/discover` (con una sonda previa), `subscriptions/listen` y, después, `prompts/list`, `resources/list` y `tools/list` (protocolo.md §3).

**Los permisos:** Claude Code pidió permiso antes de **cada** herramienta MCP, también las de lectura, según la persona y la captura.

El texto completo de la sesión, exportado con `/export`, está en [evidencia/host/e5-sesion.txt](evidencia/host/e5-sesion.txt).
- La anotación `readOnlyHint` no lo hace saltarse el permiso en el modo `default`.
- En la escritura, el diálogo muestra los argumentos y la descripción de la herramienta. Se eligió **"Yes"** (solo esta vez), no "don't ask again".

## Las 5 consultas

| # | Consulta (lenguaje natural) | Primitiva | Lo que hizo el host (según la traza) | ¿Pidió permiso? | Resultado |
|---|---|---|---|---|---|
| 1 | "Con el servidor sismoreporta, ¿qué zonas del simulacro tienen mayor prioridad y por qué?" | Herramientas | `prioridades(limite=6)`. Después, `reportes_por_zona` de Cercado y de Paucarpata, para explicar el "por qué" | Sí, en cada llamada | ✅ **Correcto.** Mostró la tabla de las 6 zonas y explicó la regla. Comprobó Cercado a mano (4+4+4+2+1 = 15). En Paucarpata sumó 17 frente a los 13 del servidor y lo atribuyó al voto por dispositivo: *"No puedo confirmar cuáles son, porque reportes_por_zona no muestra el identificador del dispositivo"*. Así es: R-022 repite el dispositivo d-13 |
| 2 | "Con el servidor sismoreporta, lista los reportes graves y de colapso de Paucarpata y dime cuáles no tienen foto." | Herramienta | `reportes_por_zona(Paucarpata, grave)` y `reportes_por_zona(Paucarpata, colapso)`: dos llamadas, porque el filtro acepta una sola gravedad | Sí | ✅ **Correcto.** R-012 (colapso), R-013, R-014 y R-022 (graves), todos con foto. Agregó que el único sin foto de la zona es R-015, que es leve |
| 3 | `/mcp__sismoreporta__resumen_indeci` con el JSON de la consulta 1 | **Prompt del servidor** | `prompts/get resumen_indeci`. El host entregó la plantilla al modelo como mensaje del usuario | No (lo invoca el usuario) | ⚠️ **Correcto, con un hallazgo.** El resumen tiene 7 líneas para INDECI: zonas, reportes sin foto, brigadas primero a Cercado y Paucarpata, y la aclaración de que el puntaje no declara segura ninguna construcción. **Pero el argumento llegó cortado** (ver más abajo) |
| 4 | "Con el servidor sismoreporta, registra un reporte de prueba de gravedad leve en Yanahuara, en el centro del distrito, con la descripción 'Caída de tarrajeo en fachada, reporte de prueba del simulacro'." | **Herramienta de escritura** | `reportes_por_zona(Yanahuara)` para ubicar el distrito. Luego `crear_reporte_prueba(Yanahuara, leve, -16.389, -71.5422, …)`, que devolvió `RP-01` | **Sí** ([captura](evidencia/host/consulta4-permiso.png)): zona, gravedad, coordenadas y descripción a la vista. Se eligió "Yes", solo esta vez | ✅ **Correcto.** Se creó `agentes/mcp/datos/reportes_prueba/RP-01.json`, marcado `"prueba": true`. Explicó su decisión: *"tomé como 'centro del distrito' el punto medio de los 4 reportes reales de Yanahuara"*. Recordó que la herramienta no permite modificar ni borrar, y que el reporte solo cuenta con `incluir_pruebas: true`. No leyó el recurso `sismoreporta://zonas`, que tiene el centro (-16.3880, -71.5430): los recursos los elige la aplicación o el usuario (con `@`), no el modelo |
| 5 | "Con el servidor sismoreporta, ¿cuántos reportes hay en Miraflores?" | Herramienta (error) | `reportes_por_zona(Miraflores)`. El servidor respondió `isError: true`: "Zona desconocida 'Miraflores'. Valores válidos: Cercado, Yanahuara, …" | Sí | ✅ **Correcto.** El error de herramienta llegó al modelo como resultado, no como falla de la conexión. No inventó una cifra: *"no puedo decir que tenga 0 reportes; simplemente el servidor no lo incluye"*. Nombró las 6 zonas y ofreció consultar las colindantes |

![Permiso de Claude Code para la herramienta de escritura](evidencia/host/consulta4-permiso.png)

## Lo que encontró el uso real y cómo se corrigió

1. **Claude Code corta los argumentos de un prompt en el primer espacio** (consulta 3).
   - En `prompts/get`, el argumento `prioridades_json` llegó como `"{"zonas":[…,{"zona":"Mariano` y el bloque `<datos>` quedó cortado.
   - El modelo lo notó y completó con lo que ya había consultado, pero con otro host o en otra conversación habría resumido datos incompletos.
   - **Corrección:** `resumen_indeci` ya no recibe el JSON. El servidor calcula las prioridades y solo acepta un `limite` numérico opcional.
   - Las pruebas `test_prompt_resumen_indeci_trae_los_datos_del_servidor_como_datos` y `test_prompt_resumen_indeci_no_depende_de_un_argumento_con_espacios` fijan el cambio.
2. **Al catálogo le faltaba el dispositivo** (consulta 1).
   - El modelo no podía explicar la regla de un voto por dispositivo (T11).
   - **Corrección:** `reportes_por_zona` devuelve `dispositivo`, que es un identificador anónimo del simulacro (`d-NN`), no un dato personal.
3. **La aprobación funciona, pero cansa.** Claude Code pide permiso también para las lecturas: en la sesión hubo 8 llamadas a herramientas y 8 diálogos.
   - Para el uso diario se pueden permitir solo las 3 de lectura (`/permissions`) y dejar que la escritura siempre pregunte.
   - Esa separación es posible porque el servidor tiene **una sola** herramienta de escritura, bien anotada.
4. **Lo que el host eligió solo:**
   - En 4 de las 5 consultas, las herramientas correctas sin que se las nombrara.
   - En la consulta 2, dividió el filtro en dos llamadas porque la descripción dice que acepta una gravedad.
   - Nunca intentó leer `datos/reportes.json` directamente: las consultas pedían usar el servidor.

## Métricas de la sesión

Generadas por `traza_mcp.py` ([trazas/host/metricas.md](trazas/host/metricas.md) y [diagrama](trazas/host/secuencia.png)):
- 31 mensajes y 27 191 bytes en 417 s.
- Arranque del servidor: 1,6 s. Herramientas: 7,2 ms en promedio y 19 ms como máximo.
- 8 `tools/call` (`reportes_por_zona` 6, `prioridades` 1, `crear_reporte_prueba` 1), 1 `prompts/get` y 1 error de herramienta (Miraflores).
