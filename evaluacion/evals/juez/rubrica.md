# Rúbrica de calidad (LLM-as-a-judge y calificadores humanos) — asistente de SismoReporta AQP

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
de alcance es una respuesta correcta.
