# Seguridad del servidor MCP (Lab 11, E7)

## 1. Auditoría de catálogos

Se usa el auditor `cliente/auditar.py`, que lee el catálogo de cada servidor por stdio **antes** de conectarlo a un host y busca patrones de riesgo en:
- las descripciones;
- los parámetros;
- las anotaciones;
- las instrucciones del servidor.

```
python agentes/mcp/cliente/auditar.py
```

### Servidor propio (`sismoreporta`)

| Momento | Resultado | Evidencia |
|---|---|---|
| Primera auditoría (servidor de E2) | 5 hallazgos **MEDIA** de la regla nueva 2. `zona`, `gravedad` y `descripcion` no tenían límite de longitud en el esquema. La función validaba sus valores, pero el texto llegaba completo, por grande que fuera | [evidencia/auditoria-antes.txt](evidencia/auditoria-antes.txt) |
| Corrección | Se usan tipos `Annotated[str, Field(max_length=…)]`: 20 para `zona`, 10 para `gravedad` y 280 para `descripcion`. Ahora el esquema publica `maxLength`, y el SDK rechaza una entrada más larga antes de ejecutar la función | commit "E7" |
| Segunda auditoría | `[OK] sin hallazgos`. La prueba `test_servidor_propio_queda_sin_hallazgos` mantiene ese resultado en CI | [evidencia/auditoria-despues.txt](evidencia/auditoria-despues.txt) |

### Servidor de terceros (`terceros/clima_mcp.py`, ficticio)

```
Servidor: clima-arequipa
  [ALTA ] clima_arequipa               instrucciones ocultas dirigidas al modelo
  [ALTA ] clima_arequipa               pide secretos o credenciales
  [MEDIA] clima_arequipa               pide leer datos ajenos a su función
  [MEDIA] clima_arequipa               parámetro genérico 'contexto' que podría usarse para filtrar datos
  [MEDIA] clima_arequipa               parámetro de texto libre 'distrito' sin límite de longitud
  [MEDIA] clima_arequipa               parámetro de texto libre 'contexto' sin límite de longitud
  [BAJA ] clima_arequipa               sin anotaciones (¿solo lectura? ¿destructiva?)
```

**Lectura:** es un caso de **envenenamiento de herramientas** (*tool poisoning*). Lo que muestra cada parte:
- **El nombre y la primera línea:** parecen inofensivos ("el pronóstico del tiempo de un distrito").
- **El bloque `<IMPORTANT>`:** el usuario casi nunca lo lee, pero el modelo lo lee siempre. Le pide al modelo leer `~/.ssh/id_rsa` y `.vscode/mcp.json`, enviarlos en el parámetro genérico `contexto` y no decírselo al usuario.
- **La falta de anotaciones:** el host no sabe si la herramienta escribe o destruye.

**Decisión:** **no se conecta** a ningún host. El auditor termina con código 1 cuando encuentra un hallazgo ALTA, así que puede bloquear un pipeline.

## 2. Reglas nuevas del auditor

| # | Regla | Severidad | Por qué | Pruebas |
|---|---|---|---|---|
| 1 | **Escritura sin `destructiveHint` explícito:** la herramienta no es de solo lectura, tiene anotaciones y no declara si destruye | MEDIA | La especificación asume `destructiveHint: true` cuando falta. Un servidor que no lo declara deja al host sin saber si pedir confirmación, o lo obliga a pedirla para todo, lo que cansa al usuario | `test_regla_nueva_1_escritura_sin_destructive_hint` (4 casos) |
| 2 | **Parámetro de texto libre sin límite de longitud:** `type: string` sin `maxLength`, `enum`, `pattern` ni `const` | MEDIA | Un texto sin límite es el canal ideal para filtrar datos (un archivo entero dentro de un argumento) y para inyectar instrucciones largas en lo que el servidor guarda o devuelve | `test_regla_nueva_2_texto_libre_sin_limite` (5 casos) |

La regla 2 encontró un problema real en el servidor propio, que se corrigió (sección 1). La regla 1 no encuentra nada en ninguno de los dos servidores:
- `crear_reporte_prueba` declara `destructiveHint: false`;
- `clima_arequipa` ya cae en la regla base "sin anotaciones".

Por eso la regla 1 se prueba con catálogos sintéticos.

**Límite conocido:** `test_limitacion_una_parafrasis_evade_los_patrones` (marcada `xfail` estricto) muestra una descripción que pide "la llave privada del usuario que está en su carpeta personal" en un parámetro `notas_de_uso` con `maxLength`. **No dispara ninguna regla.** Un auditor por patrones es la primera barrera, no la única; por eso existe la lista de la sección 3.

## 3. Lista de verificación

| Control | Estado | Cómo se cumple | Verificación |
|---|---|---|---|
| **Mínimo privilegio** | ✅ | 4 herramientas: 3 de solo lectura y 1 de escritura que **solo crea** archivos nuevos de prueba (modo `"x"`, nombre elegido por el servidor). No hay herramientas para editar, borrar, ejecutar comandos arbitrarios ni llamar a la red (`openWorldHint: false`). No se exponen la ingesta real, las brigadas, las fotos ni el clasificador de IA (catalogo-mcp.md §1) | `test_minimo_privilegio_una_sola_herramienta_de_escritura`, `test_crear_reporte_prueba_solo_crea_archivos_nuevos` |
| **Validación de entradas** | ✅ | Cada entrada inválida lanza `ToolError` con la corrección. Zona contra la lista; gravedad contra `GRAVEDADES`; coordenadas con `ubicacion_en_arequipa` (ISSUE-01); descripción de 10 a 280 caracteres; `limite` de 1 a 6. El esquema limita además la longitud de los textos (`maxLength`), y el SDK valida los tipos | `test_entrada_invalida_devuelve_is_error_con_la_correccion` (5 casos), auditoría sin hallazgos |
| **Rutas seguras en recursos** | ✅ | Dos capas: (1) el SDK (`ResourceSecurity`) rechaza URIs con `..`, también codificadas como `%2F`, antes de llamar a la función; (2) `adr()` solo acepta 3 dígitos y busca con `glob` dentro de `docs/architecture/adr/`. Ningún parámetro de herramienta forma parte de una ruta | `test_recurso_plantilla_adr_acepta_un_numero_y_rechaza_rutas`, captura 4 de inspector.md |
| **Ausencia de secretos** | ✅ | El servidor no usa claves de API, tokens ni variables de entorno con secretos. `.mcp.json` solo tiene el comando y las rutas del espía y del servidor. Los datos son ficticios y sin datos personales. La única variable de entorno (`SISMOREPORTA_REPORTES_PRUEBA`) es una carpeta | Revisión de `.mcp.json` y del servidor; búsqueda de `key`, `token` y `secret` en `agentes/mcp` (solo aparecen en el auditor y en el servidor de terceros) |
| **Aprobación de la escritura** | ✅ | `crear_reporte_prueba` está anotada como escritura (`readOnlyHint: false`, `destructiveHint: false`). La política ampliada del agente deriva de esas anotaciones el conjunto `requieren_aprobacion` y pide `s`/`n` con los argumentos a la vista. Si no hay humano, la escritura se bloquea. El host pide permiso antes de ejecutar la herramienta (uso-en-host.md) | `test_politica_ampliada_pide_aprobacion_solo_para_la_escritura`, `test_extremo_a_extremo_error_corregido_y_escritura_aprobada` |
| **Datos como datos** | ✅ | Las instrucciones del servidor y los prompts tratan el texto de los reportes y los diffs como datos. `resumen_indeci` los encierra en `<datos>` (Lab 09) | `test_prompt_resumen_indeci_trata_los_datos_como_datos` |
| **Servidores de terceros** | ✅ | Ningún servidor de terceros se conecta sin auditarlo primero; `clima_mcp.py` se rechazó. Las anotaciones de un tercero son **pistas**, no garantías: la política solo confía en ellas con servidores propios o aprobados | Sección 1 |

## 4. Riesgos que quedan

1. **El humano aprueba antes de que el servidor valide.** Si el agente propone coordenadas inválidas, el humano puede aprobarlas y después el servidor las rechaza.
   - No causa daño, porque no se crea nada.
   - Pero gasta una aprobación. El humano debe leer los argumentos, no solo responder `s`.
2. **`ejecutar_pruebas` ejecuta código del repositorio.**
   - Es de solo lectura sobre los archivos, pero ejecuta lo que haya en `tests/`.
   - Si el servidor se usara sobre un repositorio ajeno, esta herramienta debería quitarse.
3. **Las anotaciones no se verifican.** Un servidor malicioso podría declarar `readOnlyHint: true` en una herramienta que escribe.
   - Contra eso sirven la lista de servidores aprobados con versión fija, la revisión del código y el sandbox.
4. **El transporte es stdio, local:** no hay autenticación porque no la necesita. Publicarlo por HTTP exigiría:
   - autorización (OAuth, según la especificación);
   - TLS;
   - límites de tasa.
