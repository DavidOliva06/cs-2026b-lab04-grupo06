# Catálogo del servidor MCP `sismoreporta` (Lab 11, E1)

**Para qué sirve:** que el equipo y su agente del Lab 10 consulten los reportes del simulacro y la priorización de zonas desde cualquier host MCP (VS Code con Copilot, Claude Code o el agente propio), sin reescribir las herramientas para cada uno.

**Qué código usa:** el servidor llama al código de dominio que ya existe:
- `modulo.priorizacion.puntajes` y `zonas_priorizadas` (RF-03, con la corrección del ISSUE-03);
- `modulo.entrada.ubicacion_en_arequipa` (corrección del ISSUE-01);
- `modulo.ia.puerto.GRAVEDADES` (Lab 07).

**Datos:** son **ficticios**: 24 reportes del simulacro en [../datos/reportes.json](../datos/reportes.json), en 6 distritos, sin datos personales.

## 1. Qué se expone y con qué primitiva

| Capacidad | Primitiva | ¿Escribe? | Justificación |
|---|---|---|---|
| Reportes de una zona, filtrados por gravedad | Herramienta `reportes_por_zona` | No | Consulta con parámetros que elige el modelo. Devuelve como máximo 20 reportes para no saturar el contexto |
| Ranking de zonas por prioridad | Herramienta `prioridades` | No | Cálculo con la regla del dominio (RF-03 y T11). Su salida es estructurada (`outputSchema`), así el host la procesa sin interpretar texto |
| Estado de las pruebas | Herramienta `ejecutar_pruebas` | No | Verificación rápida; no modifica archivos |
| ★ Registrar un reporte de prueba del simulacro | Herramienta `crear_reporte_prueba` | **Sí, solo crea** | Es la única escritura. Crea un archivo nuevo `datos/reportes_prueba/RP-NN.json` marcado como prueba. Nunca edita, sobrescribe ni borra |
| Escala de daños y pesos | Recurso `sismoreporta://escala-danos` | No | Contexto estable (gravedades, pesos y la regla de los reportes sin foto); lo incluye el host, no el modelo |
| Zonas y su centro aproximado | Recurso `sismoreporta://zonas` | No | Contexto estable; permite que el modelo use coordenadas válidas al crear un reporte de prueba |
| Decisiones de arquitectura | Recurso plantilla `sismoreporta://adr/{numero}` | No | Un ADR por número de 3 dígitos; rechaza cualquier otra cosa (rutas con `..`) |
| Resumen para INDECI | Prompt `resumen_indeci` | No | Plantilla del equipo que el usuario invoca con las prioridades del día; trata los datos como datos (Lab 09) |
| Revisar un cambio | Prompt `revisar_cambio` | No | Plantilla de revisión de código del equipo aplicada a un diff |

**Lo que NO se expone, y por qué:**
- **La ingesta real de reportes y la asignación de brigadas:** son escrituras con efecto en el mundo real.
- **El clasificador de IA del Lab 07:** el servidor no debe llamar a un LLM (ADR-001).
- **Las fotos:** son datos personales potenciales.
- **Herramientas para editar o borrar archivos:** el agente del Lab 10 ya las tiene en su sandbox y no deben salir por un protocolo compartido.

## 2. Descripciones, escritas antes de programar

Son el texto que leerá el modelo. Cada una dice qué hace la herramienta, el formato de cada parámetro, los valores válidos y qué devuelve.

**`reportes_por_zona(zona, gravedad="")`**
- Lista los reportes del simulacro de un distrito de Arequipa.
- `zona`: nombre del distrito, sin distinguir mayúsculas. Valores válidos: Cercado, Yanahuara, Cayma, Paucarpata, Mariano Melgar, Socabaya.
- `gravedad` (opcional): leve, moderado, grave o colapso; vacío devuelve todas.
- Devuelve como máximo 20 reportes con id, gravedad, si tiene foto, ubicación y fecha. Los reportes de prueba vienen marcados con `"prueba": true`.

**`prioridades(limite=5, incluir_pruebas=False)`**
- Ordena las zonas de mayor a menor puntaje con la regla de RF-03: la suma de pesos por gravedad (leve 1, moderado 2, grave 4, colapso 8; colapso pasó de 4 a 8 en la HU-02, el 2026-12-05), con un voto por dispositivo y zona (T11), y un reporte sin foto aporta solo 1.
- `limite`: entre 1 y 6.
- `incluir_pruebas`: también cuenta los reportes de prueba creados con `crear_reporte_prueba`.
- Devuelve una lista de `{zona, puntaje, reportes, sin_foto}` y la regla aplicada.

**`ejecutar_pruebas()`**
- Ejecuta la suite de pruebas (pytest) del proyecto y devuelve la línea de resumen.
- No modifica archivos.

**`crear_reporte_prueba(zona, gravedad, latitud, longitud, descripcion)`** (escritura)
- Crea un archivo **nuevo** `datos/reportes_prueba/RP-NN.json` con un reporte **de prueba** del simulacro. No modifica ni borra nada existente.
- `zona`: uno de los 6 distritos.
- `gravedad`: leve, moderado, grave o colapso.
- `latitud` y `longitud`: grados decimales dentro de la región Arequipa (latitud entre -17,30 y -14,60; longitud entre -75,10 y -70,80).
- `descripcion`: entre 10 y 280 caracteres, sin datos personales.
- Devuelve el id creado y la ruta del archivo.

## 3. Por qué la escritura no puede causar daño irreversible

1. **Solo crea:**
   - el nombre del archivo lo elige el servidor (siguiente número libre), no el modelo;
   - se abre en modo exclusivo (`"x"`), así que si el archivo ya existe la llamada falla en lugar de sobrescribirlo;
   - no hay herramienta para editar ni borrar.
2. **Está confinada:** escribe solo en `agentes/mcp/datos/reportes_prueba/`. Ningún parámetro forma parte de la ruta.
3. **Es un dato de prueba:**
   - cada archivo lleva `"prueba": true`;
   - la priorización lo ignora salvo que se pida `incluir_pruebas=True`;
   - no llega a la ingesta real ni a las brigadas.
4. **Se valida todo con el código de dominio:**
   - la zona, contra la lista;
   - la gravedad, contra `GRAVEDADES`;
   - las coordenadas, con `ubicacion_en_arequipa` (ISSUE-01);
   - el largo de la descripción.

   Un error devuelve `isError: true` con un mensaje que dice cómo corregirlo.
5. **Está anotada:** `readOnlyHint=False`, `destructiveHint=False`, `idempotentHint=False` y `openWorldHint=False`. El host y la política del agente (E4) piden **aprobación humana** antes de ejecutarla.
6. **Se puede deshacer a mano:** borrar el archivo creado devuelve el sistema al estado anterior.

## 4. Cambios al catálogo después de E1

Las secciones anteriores son el diseño de E1. Las pruebas, el auditor, el host y el agente provocaron estos cambios:

| Cambio | Origen | Evidencia |
|---|---|---|
| `maxLength` en `zona` (20), `gravedad` (10) y `descripcion` (280) | El auditor, regla nueva 2 (E7) | seguridad.md §1 |
| Descripciones más breves, sin repetir el esquema ni la ruta interna del archivo; la escritura dice que las coordenadas son negativas; sin `outputSchema` en `ejecutar_pruebas` | La optimización de E6: ≈ 19 % menos de tokens por llamada al modelo | protocolo.md §4 |
| "Un reporte sin foto vale 1, sea cual sea su gravedad", en lugar de "suma 1" | El agente advirtió la ambigüedad (E6) | protocolo.md §4 |
| `reportes_por_zona` devuelve `dispositivo` | El host no podía explicar la regla de un voto por dispositivo (E5) | uso-en-host.md |
| El prompt `resumen_indeci(limite="5")` calcula las prioridades en el servidor y ya no recibe el JSON | Claude Code corta los argumentos de un prompt en el primer espacio (E5) | uso-en-host.md |

La escritura sigue siendo una sola, solo crea archivos y conserva sus anotaciones.
