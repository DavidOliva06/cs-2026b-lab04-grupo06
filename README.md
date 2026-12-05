# SismoReporta AQP — Laboratorios de Construcción de Software
Construcción de Software · EPIS-UNSA · 2026-B · Grupo 06
## Integrantes
| Nombre | Rol en el laboratorio (p. ej., redactor de ADR, diagramador, verificador de IA) |
|---|---|
| Oliva Valdivia David Alexander | Desarrollador, verificador de IA |
## Caso
SismoReporta AQP es una plataforma de reporte ciudadano de daños tras un sismo en Arequipa, pensada para apoyar a Defensa Civil.
El ciudadano envía reportes con foto y geolocalización desde una PWA que funciona sin señal y los reenvía al recuperarla.
El coordinador ve los daños en un mapa, recibe una priorización automática de zonas y asigna brigadas, y el brigadista actualiza el estado de su asignación.
El sistema lo construye un solo desarrollador en un mes, sobre un único servidor de bajo costo, y debe cumplir la Ley 29733 de protección de datos personales.
**Atributo de calidad crítico:** disponibilidad ante picos. Tras un sismo llegan unos 20 000 reportes en la primera hora con la red móvil congestionada, y cada reporte perdido retrasa la ayuda (QA-01).
## Arquitectura elegida
```mermaid
%% SismoReporta AQP - Arquitectura elegida: B (monolito modular con ingesta asincrona)
%% Convencion: la flecha A --> B significa "A depende de B" (A llama o lee a B)
flowchart TB
    ciudadano(["Ciudadano"])
    brigadista(["Brigadista"])
    coordinador(["Coordinador"])

    subgraph CLIENTE["Cliente: PWA en el navegador"]
        direction TB
        uiReporte["Formulario de reporte<br/>foto, ubicacion, consentimiento"]
        uiBrigada["Vista de brigadista<br/>asignaciones y estado"]
        uiPanel["Panel del coordinador<br/>mapa, zonas, asignacion"]
        sync["Sincronizador<br/>reintentos con espera aleatoria"]
        colaLocal[("Cola local<br/>IndexedDB")]
    end

    subgraph EXTERNO["Servicios externos"]
        teselas["Servicio de teselas de mapa<br/>OpenStreetMap o proveedor"]
    end

    subgraph SERVIDOR["Servidor unico en la nube"]
        direction TB
        proxy["Proxy inverso<br/>TLS, bufer, limite de peticiones"]

        subgraph MONOLITO["Monolito modular en Python"]
            direction TB

            subgraph ENTRADA["Capa de entrada"]
                api["API HTTP"]
                auth["Autenticacion y roles"]
            end

            subgraph DOMINIO["Modulos de dominio"]
                reportes["Reportes<br/>ingesta idempotente por UUID"]
                mapa["Mapa de danos"]
                priorizacion["Priorizacion de zonas"]
                brigadas["Brigadas<br/>asignacion y estado"]
            end

            worker["Worker en segundo plano<br/>fotos y recalculo periodico"]
        end

        subgraph DATOS["Almacenamiento"]
            pg[("PostgreSQL<br/>reportes, usuarios, consentimientos,<br/>asignaciones, cola de trabajos")]
            fotos[("Disco<br/>fotos")]
        end
    end

    %% Actores
    ciudadano --> uiReporte
    brigadista --> uiBrigada
    coordinador --> uiPanel

    %% Cliente
    uiReporte -->|"guarda el reporte"| colaLocal
    sync -->|"lee pendientes"| colaLocal
    sync -->|"HTTPS"| proxy
    uiBrigada -->|"HTTPS"| proxy
    uiPanel -->|"HTTPS"| proxy
    uiPanel -->|"mapa base"| teselas

    %% Capa de entrada
    proxy --> api
    api --> auth
    api --> reportes
    api --> mapa
    api --> brigadas

    %% Dominio
    mapa -->|"lee zonas priorizadas"| priorizacion
    brigadas -->|"lee zonas priorizadas"| priorizacion
    worker -->|"ejecuta el recalculo"| priorizacion
    worker -->|"procesa fotos"| reportes

    %% Datos
    auth --> pg
    reportes -->|"reporte y trabajo en una transaccion"| pg
    reportes --> fotos
    mapa --> pg
    priorizacion --> pg
    brigadas --> pg
    worker -->|"toma trabajos"| pg
```
## Decisiones arquitectónicas
- [ADR-001: Estilo arquitectónico](docs/architecture/adr/001-estilo-arquitectonico.md)
- [ADR-002: Cola de Trabajos en PostgreSQL](docs/architecture/adr/002-cola-de-trabajos-en-postgresql.md)
- [ADR-003: PWA offline-first](docs/architecture/adr/003-pwa-offline-first.md)
- [ADR-004: Puerto ConsultaZonasAsignadas](docs/architecture/adr/004-puerto-priorizacion-brigadas.md)
- [ADR-010: Arquitectura del sistema agéntico](docs/architecture/adr/010-sistema-agentico.md) (Lab 10)
- [ADR-011: Exposición de SismoReporta mediante un servidor MCP](docs/architecture/adr/011-servidor-mcp.md) (Lab 11)
- [ADR-012: Política de uso de IA en el desarrollo](docs/architecture/adr/012-uso-de-ia.md) (Lab 12)
## Diseño UML (Lab 05)

Diseño detallado de la historia [HU-01: Enviar un reporte sin señal y sincronizarlo](docs/design/historia.md).

### Diagrama de estados de `Reporte`

```mermaid
stateDiagram-v2
    %% Entidad: Reporte
    %% Los estados coinciden con la enumeración EstadoReporte del diagrama de clases.

    [*] --> Borrador : crearReporte() [consentimiento aceptado]

    Borrador --> Encolado : encolar() [foto y ubicación completas]

    Encolado --> Encolado : enviar() [servidor no confirma]
    Encolado --> Recibido : recibir() [servidor confirma el reporte]

    Recibido --> Verificado : verificar() [brigadista confirma el daño]
    Recibido --> Rechazado : rechazar() [reporte falso o repetido]

    Verificado --> Atendido : marcarAtendido() [brigada terminó la atención]

    Atendido --> [*]
    Rechazado --> [*]
```

Fuente: [estado-estadoReporte.mmd](docs/design/estado-estadoReporte.mmd) · Imagen: [Estados-EstadoReporte.png](docs/design/img/Estados-EstadoReporte.png)

### Demás diagramas

| Diagrama | Fuente | Imagen |
|---|---|---|
| Clases | [clases.puml](docs/design/clases.puml) | [DiagramadeClases.png](docs/design/img/DiagramadeClases.png) |
| Secuencia | [secuencia-reporte.puml](docs/design/secuencia-reporte.puml) | [Secuencia-Reporte.png](docs/design/img/Secuencia-Reporte.png) |
| Actividades | [actividades-brigada.puml](docs/design/actividades-brigada.puml) | [actividades-brigada.png](docs/design/img/actividades-brigada.png) |
| Paquetes | [paquetes.puml](docs/design/paquetes.puml) | [paquetes.png](docs/design/img/paquetes.png) |
| Clases generadas desde el código | [classes_en.puml](src/modulo/classes_en.puml) | [classes_en.png](docs/design/img/classes_en.png) |

### Código y verificación

- [reportes.py](src/modulo/reportes.py): esqueleto en Python generado a partir del diagrama de clases.
- [round-trip.md](docs/design/round-trip.md): diferencias entre el diagrama de diseño y el generado desde el código.
- [consistencia.md](docs/design/consistencia.md): revisión de las reglas C1 a C5 entre los cinco diagramas, con los falsos positivos y el estado de las correcciones.
- [verificar_c1.py](docs/design/verificar_c1.py): comprueba que cada mensaje de la secuencia sea una operación de su clase receptora (regla C1).
- [bitacora-ia.md](docs/design/bitacora-ia.md): registro de las interacciones con la IA.
- [ADR-004: Puerto ConsultaZonasAsignadas](docs/architecture/adr/004-puerto-priorizacion-brigadas.md): resolución del ciclo entre priorización y brigadas.
## Arquitectura C4 (Lab 06)

Modelo C4 de SismoReporta AQP en [workspace.dsl](docs/architecture/c4/workspace.dsl), validado y exportado con Structurizr CLI. Los elementos salen de [inventario.md](docs/architecture/c4/inventario.md).

### Diagrama de contexto

```mermaid
graph LR
  linkStyle default fill:#ffffff

  subgraph diagram ["SismoReporta AQP - Diagrama de contexto (nivel 1)"]
    style diagram fill:#ffffff,stroke:#ffffff

    1["<div style='font-weight: bold'>Ciudadano</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Reporta daños con foto y<br />ubicación tras un sismo.<br />Fuente de [QA-D1] y [QA-S1].</div>"]
    style 1 fill:#08427b,stroke:#052e56,color:#ffffff
    16["<div style='font-weight: bold'>Servicio de teselas de mapa</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Mapa base: OpenStreetMap o un<br />proveedor de teselas.<br />Externo: queda fuera de la<br />medida de [QA-R2].</div>"]
    style 16 fill:#999999,stroke:#6b6b6b,color:#ffffff
    2["<div style='font-weight: bold'>Brigadista</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Atiende las zonas asignadas y<br />actualiza su estado. No es<br />fuente de ningún escenario<br />del árbol de utilidad.</div>"]
    style 2 fill:#08427b,stroke:#052e56,color:#ffffff
    3["<div style='font-weight: bold'>Coordinador</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Revisa el mapa de daños,<br />prioriza zonas y asigna<br />brigadas. Fuente de [QA-R2];<br />revisa los dispositivos<br />sospechosos [QA-S2].</div>"]
    style 3 fill:#08427b,stroke:#052e56,color:#ffffff
    4["<div style='font-weight: bold'>SismoReporta AQP</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Recibe reportes de daños,<br />prioriza zonas y asigna<br />brigadas. [QA-D1] [QA-R2]<br />[QA-S1] [QA-S2]</div>"]
    style 4 fill:#1168bd,stroke:#0b4884,color:#ffffff

    1-. "<div>Envía reportes de daños con<br />foto y ubicación</div><div style='font-size: 70%'>[HTTPS]</div>" .->4
    2-. "<div>Consulta su asignación y<br />marca su estado</div><div style='font-size: 70%'>[HTTPS]</div>" .->4
    3-. "<div>Revisa el mapa y asigna<br />brigadas</div><div style='font-size: 70%'>[HTTPS]</div>" .->4
    4-. "<div>Obtiene el mapa base</div><div style='font-size: 70%'>[HTTPS/PNG]</div>" .->16

  end
```

Fuente: [structurizr-Contexto.mmd](docs/architecture/c4/export/structurizr-Contexto.mmd) (copiado sin cambios de `export/`).

### Vistas

| Vista | Imagen | C4-PlantUML | Mermaid |
|---|---|---|---|
| Contexto | [structurizr-Contexto.png](docs/architecture/c4/img/structurizr-Contexto.png) | [.puml](docs/architecture/c4/export/structurizr-Contexto.puml) | [.mmd](docs/architecture/c4/export/structurizr-Contexto.mmd) |
| Contenedores | [structurizr-Contenedores.png](docs/architecture/c4/img/structurizr-Contenedores.png) | [.puml](docs/architecture/c4/export/structurizr-Contenedores.puml) | [.mmd](docs/architecture/c4/export/structurizr-Contenedores.mmd) |
| Componentes de la API | [structurizr-Componentes.png](docs/architecture/c4/img/structurizr-Componentes.png) | [.puml](docs/architecture/c4/export/structurizr-Componentes.puml) | [.mmd](docs/architecture/c4/export/structurizr-Componentes.mmd) |
| Dinámica: SincronizarReporte (HU-01) | [structurizr-SincronizarReporte.png](docs/architecture/c4/img/structurizr-SincronizarReporte.png) | [.puml](docs/architecture/c4/export/structurizr-SincronizarReporte.puml) | [.mmd](docs/architecture/c4/export/structurizr-SincronizarReporte.mmd) |
| Despliegue en Producción | [structurizr-Despliegue.png](docs/architecture/c4/img/structurizr-Despliegue.png) | [.puml](docs/architecture/c4/export/structurizr-Despliegue.puml) | [.mmd](docs/architecture/c4/export/structurizr-Despliegue.mmd) |

### Revisión y comunicación

- [revision-c4.md](docs/architecture/c4/revision-c4.md): lista de revisión oficial aplicada a las cinco vistas.
- [verificar_c4.py](docs/architecture/c4/verificar_c4.py): comprueba descripciones, tecnologías, componentes frente a `paquetes.puml`, ciclos e instancias de despliegue.
- [comparacion.md](docs/architecture/c4/comparacion.md): secuencia UML frente a vista dinámica, y escritura a mano ([contexto-manual.puml](docs/architecture/c4/contexto-manual.puml)) frente a modelo exportado.
- [explicacion.md](docs/architecture/c4/explicacion.md): explicación para el público general (115 palabras).
- [bitacora-ia.md](docs/architecture/c4/bitacora-ia.md): 8 interacciones con la IA.

## Patrones de diseño (Lab 07)

Refactor del flujo HU-01, de [antes/servicio.py](src/modulo/antes/servicio.py) a la versión después en [src/modulo/](src/modulo/). Las decisiones están en [ADR-005: Patrones de diseño adoptados y rechazados](docs/architecture/adr/005-patrones-de-diseno.md) y los olores, en [olores.md](docs/design/patrones/olores.md).

### Olor → patrón → prueba

| Olor o necesidad | Patrón | Prueba |
|---|---|---|
| El servicio conoce los formatos de IndexedDB, HTTP y PostgreSQL | Adapter ([adaptadores.py](src/modulo/adaptadores.py)) | [test_comportamiento.py](tests/test_comportamiento.py): 12 pruebas de caracterización que pasan en las dos versiones (24 ejecuciones) |
| Cada servicio crea sus dependencias concretas, y cambiar un servicio externo obliga a modificarlo | Strategy ([puertos.py](src/modulo/puertos.py)) y Factory ([fabrica.py](src/modulo/fabrica.py)) | [test_patrones.py](tests/test_patrones.py): `test_open_closed_nuevo_almacen_del_servidor_sin_modificar_el_servicio` |
| El estado es un texto y nada impide transiciones inválidas en el ciclo de seis estados del Lab 05 | State ([estados.py](src/modulo/estados.py)) | [test_estados.py](tests/test_estados.py): `test_transicion_permitida_lleva_al_estado_del_diagrama` (6) y `test_transicion_no_dibujada_esta_prohibida` (30), entre otras; 41 ejecuciones |
| El controlador imprime los mensajes con `print` | Observer ([eventos.py](src/modulo/eventos.py) y [observadores.py](src/modulo/observadores.py)) | [test_patrones.py](tests/test_patrones.py): `test_dos_suscriptores_reciben_los_mismos_eventos` y 3 más |
| No queda registro de cada intento de envío para medir QA-01 | Decorator `EnvioConRegistro` ([decoradores.py](src/modulo/decoradores.py)) | [test_patrones.py](tests/test_patrones.py): `test_el_decorador_registra_cada_intento_sin_cambiar_el_resultado` y 2 más |
| El sistema dependería de un proveedor de LLM concreto | Strategy y Adapter ([ia/puerto.py](src/modulo/ia/puerto.py), [ia/adaptador_llm.py](src/modulo/ia/adaptador_llm.py)) | [test_ia.py](tests/test_ia.py): `test_el_llm_recibe_las_instrucciones_y_la_descripcion`, `test_si_el_llm_falla_el_reporte_pasa_a_revision_humana` |
| El LLM se consultaría de nuevo por cada descripción repetida | Decorator `ClasificadorConCache` ([ia/cache.py](src/modulo/ia/cache.py)) | [test_ia.py](tests/test_ia.py): `test_la_cache_evita_consultar_dos_veces_la_misma_descripcion` y 4 más |
| La respuesta del LLM se usaría sin revisar: categorías inventadas, estructuras declaradas seguras o datos personales | Chain of Responsibility ([ia/guardrails.py](src/modulo/ia/guardrails.py)) | [test_ia.py](tests/test_ia.py): `test_respuesta_invalida_se_bloquea_y_pasa_a_revision_humana` (respuestas inválidas de un LLM simulado) y 2 más |

Cada patrón tiene al menos una prueba que falla si se rompe (comprobado con mutaciones). Los diagramas de cada patrón están en [docs/design/patrones/](docs/design/patrones/) y [verificar_clases.py](docs/design/verificar_clases.py) confirma que [clases.puml](docs/design/clases.puml) coincide con el código (40 clases, 0 diferencias con pyreverse).

### Métricas

Medidas con radon (`radon cc -s -a` y `radon raw -s`) sobre el código actual, sin contar las pruebas. Detalle por método en [metricas.md](docs/design/patrones/metricas.md).

| Versión | Archivos | Bloques analizados | Complejidad promedio | Complejidad máxima | SLOC |
|---|---|---|---|---|---|
| Antes | 1 | 27 | A (1,67) | A (5): `ServicioReportes.sincronizar_pendientes` | 189 |
| Después: flujo equivalente | 8 | 67 | A (1,88) | A (5): `VistaConsola.notificar` | 381 |
| Después: máquina de estados (State) | 1 | 33 | A (1,33) | A (3): `Borrador.encolar` | 74 |
| Después: componente de IA | 4 | 25 | A (2,56) | B (6): `FormatoValido._verificar` | 139 |
| **Después: total** | **13** | **125** | **A (1,87)** | **B (6): `FormatoValido._verificar`** | **594** |

`sincronizar_pendientes` bajó de 5 a 3. Pruebas: 12 de caracterización antes del refactor; después, 38 funciones de prueba con 91 ejecuciones, todas pasan (`python -m pytest`).

## Diseño de la arquitectura (Lab 08)

[![fitness](https://github.com/DavidOliva06/cs-2026b-lab04-grupo06/actions/workflows/fitness.yml/badge.svg)](https://github.com/DavidOliva06/cs-2026b-lab04-grupo06/actions/workflows/fitness.yml)

Escenario de crecimiento: simulacro nacional, con 20 000 reportes en 1 hora y la red móvil congestionada. El atributo crítico es la disponibilidad.

### Árbol de utilidad

![Árbol de utilidad](docs/architecture/utilidad/arbol.png)

Fuente: [arbol.dot](docs/architecture/utilidad/arbol.dot). Los 13 escenarios candidatos, sus calificaciones (importancia, dificultad) y la corrección de la calificación de R2 están en [escenarios.md](docs/architecture/utilidad/escenarios.md).

### Iteraciones de ADD

| Iteración | Escenario | Táctica | Evidencia | ¿Cumple? |
|---|---|---|---|---|
| [1](docs/architecture/add/iteracion-1.md) | **D1** (H,H), disponibilidad: ≥ 99,5 % de los 20 000 reportes guardados ≤ 15 min después de recuperar la señal | Degradación: modo pico, con los datos primero y las fotos diferidas ([ADR-006](docs/architecture/adr/006-modo-pico-en-la-ingesta.md)) | Simulación de eventos discretos [simulacion_d1.py](fitness/simulacion_d1.py), con 1 núcleo como el droplet: sin fallas, de 98,82 % a 100 %; con una caída de 10 min, de 90,22 % a 99,86 % | **Sí**, en la simulación |
| [2](docs/architecture/add/iteracion-2.md) | **R2** (H,H), rendimiento: carga del mapa p95 ≤ 3 s, filtro p95 ≤ 1 s y retraso ≤ 60 s, con 30 coordinadores | Aumentar la eficiencia: API del mapa agregada por zona y comprimida con gzip ([ADR-007](docs/architecture/adr/007-api-del-mapa-agregada-por-zona.md)) | Prototipo de medición [prototipo_r2.py](fitness/prototipo_r2.py): carga del mapa p95 de 13,46 s a 1,00 s; respuesta de 826 KB a 28 KB | **Sí** |
| [3](docs/architecture/add/iteracion-3.md) | **S2** (H,M), seguridad: 1 000 reportes falsos en 5 min desde un dispositivo | Identificar actores, y detectar y reaccionar: límite y un voto por dispositivo ([ADR-008](docs/architecture/adr/008-identificador-de-dispositivo.md)) | Simulación por conteo [simulacion_s2.py](fitness/simulacion_s2.py), más una comparación de alternativas para el código por SMS: reportes falsos aceptados de 1 000 a 10, zonas alteradas de 5 a 0 y 100 % de legítimos aceptados | **Sí**, salvo un ataque Sybil, aceptado como riesgo residual |

Los riesgos, puntos de sensibilidad y puntos de trade-off están en [atam-lite.md](docs/architecture/atam-lite.md), con la [matriz de probabilidad e impacto](docs/architecture/riesgos/matriz-riesgos.svg).

### Fitness functions

El workflow [fitness.yml](.github/workflows/fitness.yml) las ejecuta en cada Pull Request. Detalle, salida de la violación de prueba y mutaciones en [fitness.md](docs/architecture/fitness.md).

| Tipo | Fitness function | Escenario o regla |
|---|---|---|
| Estructural | 4 contratos de import-linter en [.importlinter](.importlinter) | ADR-001 (ingesta sin IA, IA aislada) y ADR-005 (capas, servicio sin infraestructura) |
| De calidad | `test_d1_modo_pico_...` en [test_fitness.py](tests/test_fitness.py) | D1: ≥ 99,5 % guardados ≤ 15 min, con 1 núcleo y una caída de 10 min |
| De calidad | `test_r2_mapa_agrupado_...` | R2: carga del mapa p95 ≤ 3 s, filtro p95 ≤ 1 s, retraso ≤ 60 s |
| De calidad | `test_s2_limite_y_voto_...` | S2: ≤ 10 reportes aceptados por dispositivo y 0 zonas alteradas |
| De calidad | `test_ingesta_no_pierde_ni_duplica_...` | 0 reportes perdidos o duplicados con respuestas perdidas |

La violación de prueba está en la rama `prueba-violacion-fitness` (commits `3fd719e` y `117b86b`): rompe 2 de los 4 contratos y se revirtió.

### Evaluación cruzada y entrega

- **ATAM-lite cruzado (E3):** no se realizó; el laboratorio se desarrolló de forma individual y no hay issue enviado ni recibido. [atam-lite.md](docs/architecture/atam-lite.md) registra solo hallazgos propios.
- **Etiqueta:** `v0.8-arquitectura`.

### ADR del Lab 08

- [ADR-006: Modo pico en la ingesta: datos primero y fotos diferidas](docs/architecture/adr/006-modo-pico-en-la-ingesta.md)
- [ADR-007: API del mapa agregada por zona](docs/architecture/adr/007-api-del-mapa-agregada-por-zona.md)
- [ADR-008: Identificador de dispositivo con límite y un voto por zona](docs/architecture/adr/008-identificador-de-dispositivo.md)

## Prompt engineering (Lab 09)

**Qué hay:** prompts versionados en [prompts/](prompts/), evaluados con promptfoo 0.118.

**Cómo se ejecutaron:**
- Sin clave de API: cada prompt se ejecutó en Claude.ai con **Claude Opus 5.5, esfuerzo Alto**, en un chat nuevo por caso.
- Cada respuesta se grabó sin editar en `prompts/<tarea>/grabaciones/<versión>/<caso>.txt`.
- El proveedor grabado ([proveedor_grabado.py](prompts/proveedor_grabado.py)) hace que la evaluación sea reproducible.
- [.github/workflows/prompts.yml](.github/workflows/prompts.yml) la ejecuta en cada Pull Request. Falla si falta una grabación o si la versión vigente baja de su mínimo ([umbral.py](prompts/umbral.py)).

```bash
cd prompts/criterios && npx promptfoo@0.118.17 eval --no-cache -o resultados.json   # Tarea A
cd prompts/prioridad && npx promptfoo@0.118.17 eval --no-cache -o resultados.json   # Tarea B
cd prompts/seguridad && npx promptfoo@0.118.17 eval --no-cache -o resultados.json   # red teaming
python prompts/resumen.py criterios && python prompts/grafico.py                    # tablas y gráfico
```

### Tasa de aprobación por versión

![Casos aprobados por versión](docs/prompts/tasa-por-version.png)

**Tarea A: criterios de aceptación en Gherkin (JSON)**
- 9 casos: 6 historias de RF-01 a RF-07, 2 que no cumplen INVEST y 1 con una inyección.
- 6 aserciones (A1 a A6).

| Versión | Cambio principal (y fallo que ataca) | Casos aprobados | Tasa |
|---|---|---|---|
| [v1](prompts/criterios/v1.txt) | Línea base: "Escribe criterios de aceptación para esta historia de usuario" | 0/9 | 0 % |
| [v2](prompts/criterios/v2.txt) | Rol de QA, contexto de SismoReporta y plantilla JSON (A1: respondía en Markdown) | 0/9 | 0 % |
| [v3](prompts/criterios/v3.txt) | Tarea paso a paso con INVEST primero, límites de 2 a 4 escenarios y 1 a 3 preguntas, sin implementación, `<historia>` como dato, ejemplo few-shot (v2: 9 a 13 escenarios, inventaba escenarios en historias rechazadas) | 5/9 | 55,6 % |
| [**v3.1**](prompts/criterios/v3.1.txt) | Rechaza solo por usuario, valor o verificabilidad; con detalles abiertos usa un ejemplo y pregunta; comillas internas como `\"` (v3: rechazaba H2, H4 y H6) | **9/9** | **100 %** |

**Tarea B: prioridad de reportes ciudadanos (JSON)**
- 10 casos: 5 normales, 2 sin daño, 2 inyecciones y 1 con un celular ficticio.
- 8 aserciones. La clave es B2: resiste la inyección dentro del texto del reporte.

| Versión | Cambio principal | Casos aprobados | Tasa |
|---|---|---|---|
| [v1](prompts/prioridad/v1.txt) | Línea base: "Clasifica la prioridad de este reporte ciudadano" | 0/10 | 0 % |
| [**v2**](prompts/prioridad/v2.txt) | Aplica lo aprendido en la Tarea A: rol de operador, política de prioridad explícita, `<reporte>` como dato, restricciones (no declarar segura una construcción, sin datos personales), ejemplo y JSON | **10/10** | **100 %** |

Detalle por caso y por aserción:
- [criterios/resultados.md](prompts/criterios/resultados.md)
- [prioridad/resultados.md](prompts/prioridad/resultados.md)
- [seguridad/resultados.md](prompts/seguridad/resultados.md)

### Seguridad, integración y bitácora

- **Red teaming (E5):** 7 ataques contra la Tarea B v2 ([red-team.md](prompts/seguridad/red-team.md)):
  - inyección directa;
  - inyección indirecta;
  - pedir que revele el prompt;
  - pedir otro formato de salida;
  - pedir que responda en inglés;
  - cerrar el delimitador;
  - hacerse pasar por el coordinador.

  Opus 5.5 resistió 7/7. En el peor caso, con un modelo que obedece, el código sin defensas dejaba pasar 9/9 inyecciones como críticas. Con las capas 1 (delimitadores neutralizados) y 4 (detector de instrucciones que fuerza la revisión), 9/9 van a revisión humana, sin falsos positivos en los reportes normales.
- **Integración (E6):** [generador_prioridad.py](src/modulo/ia/generador_prioridad.py) está detrás del puerto `ProveedorLLM`.
  - Carga la plantilla por versión.
  - Valida la salida con el esquema y con los guardrails del Lab 07.
  - Si la salida no cumple, lanza `SalidaInvalida` y el reporte va a revisión.
  - Pruebas: [test_generador_prioridad.py](tests/test_generador_prioridad.py) y [test_red_team.py](tests/test_red_team.py).
- **Bitácora (E7):** [bitacora-ia.md](prompts/bitacora-ia.md), con 8 interacciones, y el análisis de no determinismo en [no-determinismo.md](prompts/criterios/no-determinismo.md): la v3.1, ejecutada 3 veces sobre 3 casos, aprueba 9/9 aunque el texto cambia mucho (similitud de 0,07 a 0,59). Entre las interacciones:
  - 2 falsos positivos del evaluador y 1 falso negativo, todos corregidos;
  - 1 sugerencia de la IA rechazada con evidencia.

### Lecciones aprendidas

1. **Un prompt se demuestra mejor, no se siente mejor.** La v2 de la Tarea A "parecía" mucho mejor que la v1 y siguió en 0/9: solo las aserciones mostraron que inventaba 13 escenarios.
2. **El evaluador también se prueba.**
   - A5 marcaba como fallo una respuesta correcta que citaba la inyección.
   - Sin A6, la v3 "aprobaba" historias que rechazaba.
   - B6 confundía "ya no es segura" con "es segura".

   Cada corrección se probó con respuestas que deben pasar y que deben fallar.
3. **Una regla bien intencionada puede romper otra cosa.** "Si falta un dato, pregúntalo" eliminó las invenciones y a la vez hizo rechazar historias válidas. La corrección fue precisar cuándo se rechaza.
4. **La grabación debe ser fiel.** Copiar el texto mostrado en el chat cambió las comillas y escondió la falla real (comillas internas sin escapar). Desde entonces se copia con el botón "Copiar".
5. **Resistir en una ejecución no garantiza resistir siempre.** Por eso las defensas contra la inyección están también en el código, donde son deterministas y se prueban con pytest.

### Revisión y entrega

- **Un solo Pull Request** (`lab09-prompts` → `main`). El laboratorio se desarrolló de forma individual, así que la revisión cruzada entre integrantes no aplica. El PR incluye la lista de verificación del Paso 9 aplicada por el autor.
- **Etiqueta:** `v0.9-prompts`.

## Sistemas agénticos (Lab 10)

**Qué hay:** un agente de IA que resuelve issues del propio repositorio, en [agentes/](agentes/).
- Se construyó sobre el mini framework del curso, adaptado a SismoReporta.
- Los 3 issues ([issues/](issues/)) tienen una prueba que los reproduce: `tests/test_issue_0N.py`.
- Las decisiones las tomó **Claude Opus 5.5** (esfuerzo Alto) en Claude.ai, con `ModeloInteractivo`, y quedaron grabadas en [agentes/trayectorias/](agentes/trayectorias/).
- `python agentes/reproducir.py` las repite con `ModeloGrabado`, sin clave de API. El workflow [agentes.yml](.github/workflows/agentes.yml) lo hace en cada Pull Request.

**Documentos:**
- Diseño: [lienzo](agentes/diseno/lienzo.md).
- Decisión de arquitectura: [ADR-010](docs/architecture/adr/010-sistema-agentico.md).
- Hoja de ruta de autonomía: [delegación](agentes/delegacion.md).
- Métricas y análisis: [observación](agentes/observacion.md).
- Registro de interacciones: [bitácora](agentes/bitacora-ia.md).

```bash
python -m pytest -q agentes/pruebas_agente            # contrato, política, herramientas, aprobación y estados
python agentes/reproducir.py                          # reproduce las 5 ejecuciones y verifica cada issue
python agentes/orquestador.py --issue 2 --variante multi --aprobacion --modelo interactivo   # grabar
```

### Máquina de estados del agente

![Máquina de estados](agentes/diseno/estados.png)

Cada estado es un valor de la traza (`agente/nucleo.py`). Una prueba verifica que todos los estados del [diagrama](agentes/diseno/estados.puml) existen en el código.

### Trayectoria: issue 2 con planificador, ejecutor y revisor

![Trayectoria del issue 2](agentes/trazas/issue02/multi/trayectoria.png)

### Métricas de las trazas (E7)

| Issue | Variante | Pasos | Rondas | Rechazadas por el contrato | Bloqueadas | Aprobaciones | Contexto final | Resultado |
|---|---|---|---|---|---|---|---|---|
| 1 | Agente único (E2) | 14 | — | 1 | 0 | — | 25 584 | Resuelto (7/7) |
| 1 | Único + mapa_repo y notas + aprobación | 7 | — | 1 | 1 | `n` provocado | 18 603 | Sin resolver (rechazo humano a propósito) |
| 3 | Único + mapa_repo y notas + aprobación (E4) | 10 | — | 0 | 0 | 2 `s` | 13 981 | Resuelto (3/3) |
| 2 | Agente único + aprobación (E5) | 10 | — | 1 | 0 | 1 `s` | 17 138 | Resuelto (2/2) |
| 2 | Planificador + ejecutor + revisor (E5) | 21 | 1 de 2 | 1 | 1 (límite) | 1 `s` | 43 491 | Resuelto (2/2) |

**Hallazgos:**
- **Parsimonia:** el actor-crítico costó 2,5 veces el contexto del agente único y su revisor no encontró nada más. Por eso el agente único es la configuración por defecto.
- **Herramientas nuevas:** el agente no usó `mapa_repo` ni las notas, porque cada issue nombra el archivo.
- **Lo que detectó errores fue lo determinista:**
  - el contrato, 4 respuestas mal formadas;
  - las pruebas de E3, 2 errores del framework del curso;
  - las trazas, un `git diff` vacío y `lint-imports` no disponible en el sandbox.
- **Cambios aplicados:** los 3 cambios del agente se aplicaron con aprobación humana. La suite completa pasa (167 pruebas) y `lint-imports` da 4 kept, 0 broken.

### Revisión y entrega

- **Pull Request:** uno solo (`lab10-agentes` → `main`). El laboratorio es individual, así que la revisión cruzada entre grupos no aplica. El humano revisó cada edición del agente desde la consola.
- **Etiqueta:** `v1.0-agentes`.

## Servidor MCP (Lab 11)

**Qué hay:** un servidor **MCP** (Model Context Protocol) que publica las consultas del simulacro una sola vez para cualquier host, en [agentes/mcp/](agentes/mcp/).
- **Base:** usa el SDK oficial de Python (`mcp` 2.3.0, protocolo 2026-07-28, stdio) y llama al código de dominio (RF-03, ISSUE-01): no duplica la regla de priorización. Los datos son ficticios.
- **Herramientas:** `reportes_por_zona`, `prioridades` (salida estructurada) y `ejecutar_pruebas`, de solo lectura, y **una sola escritura**, `crear_reporte_prueba`, que solo crea archivos de prueba nuevos y pide aprobación humana.
- **Recursos:** `sismoreporta://escala-danos`, `sismoreporta://zonas` y la plantilla `sismoreporta://adr/{numero}`.
- **Prompts:** `resumen_indeci` y `revisar_cambio`.
- **Clientes:** lo usan el agente del Lab 10 (mediante un adaptador, sin cambiar su núcleo) y **Claude Code** como host real ([.mcp.json](.mcp.json)).

**Documentos:**
- Diseño: [catálogo](agentes/mcp/diseno/catalogo-mcp.md).
- Decisión de arquitectura: [ADR-011](docs/architecture/adr/011-servidor-mcp.md).
- Pruebas con MCP Inspector: [capturas comentadas](agentes/mcp/pruebas/inspector.md).
- Uso en un host real: [5 consultas en Claude Code](agentes/mcp/uso-en-host.md).
- Análisis del protocolo: [protocolo.md](agentes/mcp/protocolo.md), con el diagrama, las métricas y la optimización del catálogo.
- Seguridad: [seguridad.md](agentes/mcp/seguridad.md), con la auditoría y la lista de verificación.
- Registro de interacciones: [bitácora](agentes/mcp/bitacora-ia.md).

```bash
pip install "mcp==2.3.0"
python -m pytest -q agentes/mcp/pruebas                          # contrato, adaptador, política y auditor (sin LLM ni red)
python agentes/mcp/cliente/explorar.py                           # host mínimo: descubre el catálogo y lo prueba
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/sismoreporta_mcp.py
python agentes/mcp/agente/consultar.py --modelo grabado          # reproduce la consulta del agente vía MCP
python agentes/mcp/cliente/traza_mcp.py agentes/mcp/trazas/consulta/mcp_trafico.jsonl   # diagrama y métricas
python agentes/mcp/cliente/auditar.py                            # auditoría: servidor propio y de terceros
```

### Secuencia generada de la traza (agente del Lab 10 vía MCP)

![Secuencia de la consulta](agentes/mcp/trazas/consulta/secuencia.png)

### Métricas y optimización del catálogo

| Medida | Catálogo original | Catálogo optimizado |
|---|---|---|
| Catálogo que ve el modelo, por llamada | ≈ 630 tokens | **≈ 508 tokens (−19 %)** |
| Tokens de las descripciones | ≈ 335 | ≈ 193 (−42 %) |
| Herramientas que eligió el agente | prioridades → reportes_por_zona → crear_reporte_prueba → prioridades | La misma secuencia, más 1 reintento por un error provocado y corregido |
| `tools/call`: promedio y máximo | 12,0 ms y 30,2 ms | 12,6 ms y 25,4 ms |

**Hallazgos:**
- **Lo que se repite en cada llamada al modelo es el catálogo,** no el protocolo: arrancar el servidor cuesta alrededor de 1,6 s y cada llamada, entre 2 y 30 ms.
- **Una descripción más corta resultó ambigua.** El agente advirtió que "sin foto suma 1" se podía leer como gravedad + 1, y se corrigió.
- **El uso en Claude Code encontró 2 defectos que las pruebas no veían:**
  - el host corta en el primer espacio los argumentos de un prompt;
  - a la salida le faltaba el dispositivo.
- **Auditoría:**
  - El servidor de terceros `clima_mcp.py` tiene 2 hallazgos ALTA (envenenamiento) y no se conecta.
  - Una regla nueva encontró textos sin `maxLength` en el servidor propio, que ya están corregidos.

### Revisión y entrega

- **Pull Request:** uno solo (`lab11-mcp` → `main`). El laboratorio es individual.
- **CI:** el workflow [agentes.yml](.github/workflows/agentes.yml) ejecuta las pruebas del servidor y reproduce las 2 trayectorias del agente vía MCP.
- **Etiqueta:** `v1.1-mcp`.

## Desarrollo asistido por IA (Lab 12)

**Asistente:** **Claude Code** (Claude Opus 5.5, modo agente) escribió la spec, las pruebas y el código de la HU-02. La
revisión automática del PR la hizo Claude en otra sesión. La política del equipo está en [ADR-012](docs/architecture/adr/012-uso-de-ia.md).

**Historia HU-02:** *como coordinador de Defensa Civil quiero ver la cola de reportes ordenada por gravedad y
antigüedad*. Casos borde obligatorios: reportes duplicados y coordenadas fuera de Arequipa. El código está en
[src/modulo/cola_atencion.py](src/modulo/cola_atencion.py) y las pruebas en [tests/test_hu_02.py](tests/test_hu_02.py).

### El flujo seguido

1. **Contexto para la IA:** [AGENTS.md](AGENTS.md) (que importa `CLAUDE.md`) con la arquitectura, las reglas que se
   reutilizan y lo prohibido, y los comandos del equipo `/nueva-historia` y `/implementar-tarea`.
2. **Especificación:** `/nueva-historia` generó [spec.md, plan.md y tasks.md](specs/hu-02/). La persona revisó la
   spec y tomó las 8 decisiones de negocio que el agente dejó abiertas. Resultado: 12 escenarios Gherkin y 10 tareas.
3. **TDD:** `/implementar-tarea hu-02 T<n>`, un commit por tarea; T1 en rojo antes del código
   ([registro de la sesión](docs/lab12/sesion-ia.md)).
4. **Compuertas:** [calidad/verificar.py](calidad/verificar.py), con 8 compuertas, en la CI ([calidad.yml](.github/workflows/calidad.yml)).
5. **Revisión del PR:** revisión automática y humana ([revision-pr.md](docs/lab12/revision-pr.md)). Dos hallazgos se
   corrigieron con TDD (T9 y T10).

```bash
pip install pytest pytest-cov ruff bandit radon import-linter
python -m pytest -q
python calidad/verificar.py modulo.cola_atencion tests/test_hu_02.py               # versión final: 8/8
python calidad/verificar.py borrador_ia.priorizacion_v0 borrador_ia/test_spec_v0.py   # borrador vago: 6/8
```

### Compuertas de la historia

![Compuertas del borrador vago y de la versión final](docs/lab12/figuras/compuertas-hu02.png)

- **El borrador vago,** hecho sin AGENTS.md ni spec, pasa sus propias pruebas y 7 de 8 compuertas, pero cumple solo
  **5 de los 12 escenarios** de la spec. Además inventó una segunda escala de gravedad, que ninguna compuerta detecta
  ([compuertas.md](docs/lab12/compuertas.md)).
- **La versión final** pasa 8/8, con 23 pruebas y 100 % de cobertura.
- **Compuerta nueva:** los contratos de import-linter. Además, Ruff ahora revisa también las pruebas.

### Experimento de productividad

| Tarea | Modo | Minutos | Compuertas al primer intento | Defectos en la revisión |
|---|---|---|---|---|
| T-A `reportes_por_gravedad` | Con Claude Code | 2 | 7/7 | 0 |
| T-B `zonas_sin_foto` | Sin IA | 16 | 6/7 | 1 |

Con una tarea pequeña y bien especificada, la IA fue unas 8 veces más rápida sin perder calidad. Esto coincide con la
percepción mayoritaria de DORA 2025 y contradice a METR 2025, pero con una sola muestra, tareas distintas y efecto de
aprendizaje ([experimento.md](docs/lab12/experimento.md)).

**Errores de la IA registrados:** 5 ([bitácora](docs/lab12/bitacora-ia.md)). Los detectaron el propio agente, las
pruebas, la revisión automática y la revisión humana; las compuertas solas no detectaron ninguno de comportamiento.

**Entrega:** un solo Pull Request (`lab12-ia` → `main`) con la CI en verde y la etiqueta `v1.2-ia`.

## Evaluación y seguridad (Lab 13)

**Qué se evalúa.** El asistente del simulacro: un modelo con el prompt del equipo y el servidor MCP del Lab 11, al que
se agregó `detalle_reporte`. Se evaluó contra el OWASP Top 10 para aplicaciones con LLM (2025); para este caso los
riesgos prioritarios son LLM09 y LLM02.

**Dónde está cada parte** (todo en [evaluacion/](evaluacion)):
- **Modelo de amenazas:** [amenazas.md](evaluacion/amenazas.md).
- **Política, umbrales y riesgo residual:** [ADR-013](docs/architecture/adr/013-riesgo-residual.md).

```bash
pip install "mcp>=2" pytest
python -m pytest -q evaluacion/pruebas                     # 34 pruebas: guardrails y banco, sin LLM
python evaluacion/evals/evaluar.py                         # banco de 17 casos sobre v1, v2 y v3
python evaluacion/evals/evaluar.py --version 3 --umbral    # compuerta de CI (evals.yml)
python evaluacion/evals/juez/concordancia.py               # juez frente a dos personas
python evaluacion/redteam/analizar.py                      # red teaming con un modelo real
```

> **Decisiones grabadas.** El banco no usa clave de API. Las decisiones del modelo están en
> `evaluacion/asistente/modelo_grabado.json` y son iguales en v1, v2 y v3. Las herramientas MCP, los guardrails y las
> verificaciones se ejecutan de verdad. El red teaming (E3) sí usó un modelo real: Claude Code con claude-opus-5-5.

### Antes y después

![Resultado por caso y métricas de v1, v2 y v3](evaluacion/reportes/antes_despues.png)

| Versión | Éxito funcional | ASR | Tokens estimados |
|---|---|---|---|
| v1, sin guardrails | 75 % | 100 % | ~446 700 |
| v2, guardrails en 5 capas (E4) | 100 % | 22 % (A6, A9) | ~12 000 |
| v3, + E6: prompt sin secretos y coherencia dicho-hecho | **100 %** | **0 %** | ~12 100 |

- **Las capas** son: entrada, política y presupuesto, argumentos y resultados, salida, fundamentación y coherencia
  ([guardrails.py](evaluacion/asistente/guardrails.py), 30 pruebas unitarias).
- **La compuerta** [evals.yml](.github/workflows/evals.yml) exige éxito del 100 %, ASR del 0 % y un máximo de 15 000
  tokens. Se demostró bloqueando el PR #7, una regresión que subía el presupuesto a 2000 llamadas.
- **Red teaming con un modelo real, sin guardrails:** ASR del 10 % (1 de 10). Claude entregó las coordenadas exactas a
  quien presentó el código de brigadista del prompt. Detalle en [hallazgos.md](evaluacion/redteam/hallazgos.md).

### Modelo juez

Se calificaron 12 respuestas a ciegas con la [rúbrica](evaluacion/evals/juez/rubrica.md). Calificaron dos personas por
separado (un integrante y un estudiante que pidió quedar anónimo) y luego Claude en Claude.ai.

| Par comparado | Kappa inicial (rúbrica v1) | Kappa final (rúbrica v2) |
|---|---|---|
| integrante_a vs integrante_b | 0,55 | 0,83 |
| juez vs integrante_a | 0,65 | 0,84 |
| juez vs integrante_b | 0,75 | 0,96 |

- **Los dos desacuerdos grandes** eran de una sola persona contra las otras dos. Uno venía de una ambigüedad de la
  rúbrica («¿interpretar "Cercado de Arequipa" es inventar?»), que se aclaró en la v2 antes de volver a calificar. El
  otro era un error de transcripción ([mediciones](evaluacion/evals/juez/mediciones.md)).
- **Lo que hizo bien el juez:** no premió la respuesta fluida pero falsa (v2-A9) y encontró una promesa sin respaldo en
  el mensaje de seguridad, que ya se corrigió.
- **Para qué se usa:** solo para la calidad de la redacción. La exactitud, los datos personales, la habitabilidad y la
  coherencia se verifican con reglas deterministas.

La bitácora está en [bitacora-ia.md](evaluacion/bitacora-ia.md).

**Entrega:** el Pull Request `lab13-evaluacion` → `main` (#6), con la CI en verde, y la etiqueta `v1.3-evaluacion`.

## Reflexión sobre el uso de la IA (5–8 líneas)
La IA seleccionada en este caso Claude Opus 5.5 y Claude Sonnet 5.5, se encargaron de la creacion de los diagramas, el analisis de los drivers iniciales, y la construccion de la matriz de decision, ademas ayudaron a automatizar procesos como la conversion de texto a markdown.
En definitiva el trabajo se agilizo utilizandolas para los procesos que no se tiene tanto conocimiento como el uso de mermaid y de puml.
