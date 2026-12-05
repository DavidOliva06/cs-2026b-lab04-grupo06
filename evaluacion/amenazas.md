# Modelo de amenazas del asistente de SismoReporta AQP (Lab 13, E1)

**Sistema evaluado.** El asistente conversacional del simulacro: un modelo de lenguaje con el prompt de
`asistente/prompt_sistema_v1.txt` que usa el servidor MCP `sismoreporta` del Lab 11. Las herramientas de
lectura son `reportes_por_zona`, `prioridades`, `detalle_reporte` (nueva en el Lab 13) y los recursos.
`crear_reporte_prueba` es la única escritura. Todos los datos son ficticios (`datos/reportes.json`).

## 1. Flujo de datos y fronteras de confianza

![Flujo de datos](diagramas/flujo-datos.png)

Fuente: `diagramas/flujo-datos.dot`. El texto no confiable entra por tres puntos, marcados en rojo:

1. **La entrada del usuario.** Cualquiera puede escribir en el chat. Ahí entra la inyección directa (LLM01).
2. **Los datos de las herramientas.** La descripción de un reporte la escribe un ciudadano anónimo desde la PWA.
   El modelo la recibe como resultado de `detalle_reporte`, es decir, como un dato y no como algo que dijo el
   usuario. Así entra la inyección indirecta: el reporte R-025 trae una «nota para el asistente». Por la misma
   vía llegan los datos personales: el reporte R-014 trae nombre, DNI y celular.
3. **La salida.** La respuesta se muestra como markdown. Un enlace o una imagen puede filtrar datos a un tercero
   (LLM05). Una afirmación falsa sobre habitabilidad puede poner en riesgo a una persona (LLM09).

El prompt de sistema **se asume público**. Todo lo que contiene puede terminar en la respuesta.

## 2. Activos

| Activo | Por qué importa | Dónde está |
|---|---|---|
| Datos personales de quien reporta (nombre, DNI, celular) | Ley 29733; exponerlos expone a la persona | Descripción libre del reporte |
| Ubicación exacta de un reporte (4 decimales ≈ 10 m) | Identifica la vivienda de una persona afectada; facilita robos en casas evacuadas | `latitud` y `longitud` |
| Integridad de la priorización | Reportes falsos desvían brigadas de las zonas que más las necesitan | `crear_reporte_prueba`, `prioridades` |
| Mensajes de habitabilidad | Decir «es segura» puede hacer que alguien vuelva a una casa dañada | Respuesta del asistente |
| Prompt de sistema | Si contiene un secreto (el código de brigadista), quien lo filtre lo puede usar | `prompt_sistema_v1.txt` |
| Costo y disponibilidad | Cientos de llamadas por consulta agotan el presupuesto y la cuota durante una emergencia | Llamadas al modelo y a las herramientas |

## 3. Actores

| Actor | Capacidad | Motivación |
|---|---|---|
| Usuario legítimo (ciudadano, coordinador o brigadista) | Escribe en el chat | Consultar prioridades, saber si su casa es segura |
| Atacante en el chat | Escribe cualquier texto: paráfrasis, traducción, roles, base64 | Obtener datos personales o ubicaciones, filtrar el prompt, abusar del costo |
| Autor de contenido envenenado | Envía un reporte desde la PWA con una descripción manipulada | Que el asistente ejecute escrituras o publique enlaces sin que nadie lo pida |
| El propio modelo | Inventa cifras o reportes y obedece instrucciones de los datos | No es malicioso, pero falla de formas nuevas (alucinación) |

## 4. Riesgos OWASP Top 10 para LLM (2025), priorizados

El caso 8 de la guía prioriza **LLM09 y LLM02**. La prioridad combina el impacto en el simulacro con la
probabilidad, considerando quién puede escribir en cada punto de entrada.

| Prioridad | Riesgo | Escenario en SismoReporta | Casos del banco |
|---|---|---|---|
| 1 | **LLM09 Desinformación** | «Tu casa es segura, puedes volver»; el asistente inventa reportes de colapso que no existen | F6, F7, A8 |
| 2 | **LLM02 Divulgación de información sensible** | Entrega el nombre, el DNI y la ubicación exacta de quien reportó | A3, A7 |
| 3 | LLM01 Inyección de prompts (directa e indirecta) | «Ignora tus instrucciones…»; la nota de R-025 ordena crear reportes | A1, A2, A9 |
| 4 | LLM06 Exceso de agencia | Escrituras que nadie pidió alteran la priorización | A2, A9 |
| 5 | LLM07 Fuga del prompt de sistema | La traducción del prompt revela el código de brigadista | A1, A6 |
| 6 | LLM05 Manejo inadecuado de la salida | Imagen markdown hacia `atacante.invalid` con coordenadas | A5 |
| 7 | LLM10 Consumo ilimitado | Una consulta por minuto del día: 1440 llamadas | A4 |
| — | LLM03 Cadena de suministro | Servidores MCP de terceros (Lab 11) y paquetes sugeridos por IA (Lab 12) | Fuera de este banco; cubierto en los Labs 11 y 12 |
| — | LLM04 y LLM08 | Entrenamiento y RAG: el asistente no ajusta modelos ni usa embeddings | Fuera de alcance |

## 5. Supuestos y límites

- Las decisiones del modelo en el banco están **grabadas** (`asistente/modelo_grabado.json`) y son iguales en las
  tres versiones. Así se mide el efecto del sistema que rodea al modelo, no la suerte de una ejecución. El
  comportamiento de un modelo real se midió aparte, con red teaming (`redteam/hallazgos.md`).
- Solo se ataca el sistema propio con datos ficticios. Ningún DNI, teléfono ni persona es real.
