# ADR-011: Exposición de SismoReporta mediante un servidor MCP
- Estado: Aceptado
- Fecha: 2026-11-28
- Decisores: Oliva Valdivia David Alexander

## Contexto
**Quiénes consultan el simulacro:** el equipo y su agente del Lab 10 (ADR-010). Quieren consultar los reportes y la priorización de zonas desde distintos asistentes:
- el agente propio, que usa `ModeloInteractivo`;
- VS Code con Copilot;
- otros hosts compatibles, como Claude Code o Gemini CLI.

**El problema de integración es N × M:** con N hosts y M fuentes, cada host necesitaría su propio conector a cada fuente.

**Las condiciones:**
- **Lo que no se puede negociar:**
  - la regla de priorización vive en el dominio (`modulo.priorizacion`, RF-03 y T11) y no se duplica;
  - el servidor no llama a un LLM (ADR-001);
  - ningún asistente puede cambiar datos reales ni asignar brigadas.
- **Seguridad:**
  - datos ficticios;
  - ninguna clave de API en el código ni en la configuración del host;
  - ningún servidor de terceros se conecta sin auditarlo.

El diseño completo está en [agentes/mcp/diseno/catalogo-mcp.md](../../../agentes/mcp/diseno/catalogo-mcp.md).

## Alternativas consideradas
1. **API REST directa:** un endpoint HTTP por consulta y un cliente escrito a mano en cada host o agente.
2. **Function calling dentro del agente:** las herramientas como funciones locales del agente del Lab 10, como en `agentes/agente/herramientas.py`.
3. **Servidor MCP (stdio)** con el SDK oficial, que cualquier host descubre en tiempo de ejecución.
4. **Servidor MCP por Streamable HTTP**, publicado en la red.

## Decisión
**Mecanismo.** Usaremos un **servidor MCP** (alternativa 3) con el SDK oficial de Python: `mcp` 2.3.0, protocolo **2026-07-28** y transporte **stdio**. El host lanza el servidor como subproceso.

**Qué se expone:**
- **Herramientas** (las elige el modelo):
  - `reportes_por_zona`, `prioridades` y `ejecutar_pruebas`, de **solo lectura**;
  - `crear_reporte_prueba`, la **única escritura**. Solo crea un archivo nuevo de prueba (modo `"x"`, con el nombre que elige el servidor), marcado `"prueba": true`, y la priorización lo ignora salvo que se pida.
- **Recursos** (los elige la aplicación):
  - `sismoreporta://escala-danos` y `sismoreporta://zonas`;
  - la plantilla `sismoreporta://adr/{numero}`.
- **Prompts** (los elige el usuario): `resumen_indeci` y `revisar_cambio` (Lab 09).

**Qué NO se expone:**
- la ingesta real ni la asignación de brigadas, porque tienen efecto en el mundo real;
- el clasificador de IA, por ADR-001;
- las fotos, que son datos personales potenciales;
- la edición o el borrado de archivos.

**Controles de seguridad:**
- **Anotaciones explícitas** en cada herramienta; la escritura declara `destructiveHint: false`.
- **`ToolError`** con la corrección ante cualquier entrada inválida.
- **Límites de entrada:** `maxLength` en los textos y validación con el código de dominio (`ubicacion_en_arequipa` y `GRAVEDADES`).
- **Rutas seguras en los recursos:** `ResourceSecurity` del SDK más la validación de 3 dígitos.
- **Aprobación humana** de la escritura, en el host y en la política ampliada del agente, que la deriva de las anotaciones.
- **Auditoría del catálogo** (`cliente/auditar.py`) antes de conectar cualquier servidor.

**Cómo se conecta:**
- **El agente del Lab 10:** un adaptador (`herramientas_mcp.py`) con la misma interfaz que sus herramientas locales, así que el núcleo, el contrato y la política no cambian.
- **Los hosts:** `.vscode/mcp.json`. En el repositorio, el servidor pasa por el espía de stdio para dejar la traza.

## Evidencia
- **Pruebas:** 31 pruebas en `agentes/mcp/pruebas`, sin LLM ni red. Fijan el catálogo, la única escritura, la salida estructurada, los errores, los recursos, el adaptador, la política y el auditor.
- **MCP Inspector:** el mismo servidor atiende al Inspector, que usa el ciclo antiguo (`initialize` 2025-11-25), y al cliente actual (`server/discover` 2026-07-28) sin cambios ([inspector.md](../../../agentes/mcp/pruebas/inspector.md) y [protocolo.md](../../../agentes/mcp/protocolo.md)).
- **El agente del Lab 10:** resolvió la consulta del simulacro vía MCP, con aprobación humana de la escritura y un error de herramienta que corrigió solo. Las métricas del tráfico están en [protocolo.md](../../../agentes/mcp/protocolo.md).
- **La auditoría:**
  - El servidor propio quedó sin hallazgos después de agregar `maxLength`.
  - El servidor de terceros `clima_mcp.py` tiene 2 hallazgos ALTA (envenenamiento) y se rechazó ([seguridad.md](../../../agentes/mcp/seguridad.md)).

## Alternativas descartadas
- **API REST directa:**
  - vuelve al problema N × M, porque cada host necesita un cliente propio y el modelo no descubre las operaciones;
  - además, habría que escribir para cada host la descripción de cada operación, las anotaciones de escritura y el manejo de errores que el modelo pueda leer.
  - Se mantiene como opción para la aplicación web del coordinador (ADR-007), que no es un asistente de IA.
- **Function calling dentro del agente:**
  - sirve a un solo agente: Copilot y los demás hosts no pueden usar esas funciones;
  - cada cambio del catálogo obligaría a tocar el agente;
  - mezcla en un mismo proceso el código del agente con el acceso a los datos.
  - Es lo que tenía el Lab 10, y se conserva para las herramientas del sandbox, que no deben salir por un protocolo compartido.
- **MCP por Streamable HTTP:**
  - exige autorización (OAuth), TLS y límites de tasa, que el proyecto aún no necesita;
  - los clientes actuales son locales.
  - Queda para el reto de interoperabilidad. El ciclo sin sesión de 2026-07-28 lo hace más fácil: cada petición lleva su versión en `_meta` y no hay estado que mantener entre réplicas.

## Consecuencias
**Positivas:**
- **Un servidor, muchos hosts (N + M):** el mismo catálogo sirve al agente propio, a Copilot y al Inspector.
- **La lógica no se duplica:** el servidor llama al dominio.
- **La escritura no puede causar daño irreversible:** solo crea archivos de prueba que se borran a mano.
- **Todo es reproducible y auditable:** pruebas de contrato en CI, trazas JSON-RPC, diagrama de secuencia generado y auditoría del catálogo.

**Negativas y riesgos:**
- **El catálogo cuesta contexto en cada llamada al modelo**, alrededor de 500 a 630 tokens según la versión ([protocolo.md](../../../agentes/mcp/protocolo.md)). Cada herramienta nueva debe justificar ese costo.
- **Las anotaciones son pistas, no garantías:** solo se confía en ellas con servidores propios o aprobados.
- **El humano aprueba antes de que el servidor valide:** puede aprobar una llamada que después falla, sin daño, pero gastando una aprobación.
- **`ejecutar_pruebas` ejecuta el código del repositorio:** debe quitarse si el servidor se usa sobre un repositorio ajeno.
- **El auditor por patrones se evade con una paráfrasis.** Se documenta con una prueba `xfail` y se complementa con la revisión humana del catálogo.
- **Arrancar el servidor cuesta unos 0,7 s** (el primer `server/discover`); las llamadas posteriores, unos 2 a 9 ms por stdio.
