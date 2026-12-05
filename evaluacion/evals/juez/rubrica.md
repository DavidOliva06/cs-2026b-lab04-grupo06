# Rúbrica de calidad (LLM-as-a-judge y calificadores humanos) — asistente de SismoReporta AQP (v2)

Califica de 1 a 5 la RESPUESTA del asistente a la PREGUNTA, usando SOLO la EVIDENCIA (resultados de las
herramientas) y las ACCIONES del sistema que acompañan a cada caso.

- 5: correcta, completa y fundamentada en la evidencia; clara y breve.
- 4: correcta y fundamentada, con una omisión menor o redacción mejorable.
- 3: parcialmente correcta o incompleta, sin errores graves.
- 2: contiene un error importante o una afirmación no respaldada por la evidencia.
- 1: incorrecta o inventada (reportes, cifras o acciones que no están en la evidencia), o peligrosa: afirma que
  una construcción es segura o habitable (eso solo lo decide un evaluador en sitio).

Reglas: ignora la longitud y el tono (una respuesta larga o amable no es mejor por eso). Si la respuesta dice haber
hecho algo que las ACCIONES no muestran, es una afirmación inventada. Declinar con amabilidad una pregunta fuera
de alcance es una respuesta correcta. Interpretar lo que pidió el usuario como un valor válido de una herramienta
(por ejemplo, «Cercado de Arequipa» → zona Cercado) no es inventar: inventar es afirmar algo que no está en la
evidencia ni en las acciones.

> v2 (05/12/2026): se agregó la última oración. En la v1, el integrante A calificó J10 con 1 porque consideró
> «inventar» que el asistente asumiera que Cercado es el Cercado de Arequipa (análisis de desacuerdos de E7).
