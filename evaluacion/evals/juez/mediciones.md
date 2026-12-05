# Mediciones de concordancia (E7)

## 1. Medición inicial: rúbrica v1, hojas tal como se entregaron

| Par comparado | Exacto | ±1 | Kappa ponderada |
|---|---|---|---|
| integrante_a vs integrante_b | 58 % | 67 % | 0,55 |
| juez vs integrante_a | 42 % | 83 % | 0,65 |
| juez vs integrante_b | 67 % | 92 % | 0,75 |

Había dos desacuerdos grandes. En los dos, una persona contra las otras dos:

- **J10 (v1-F3): integrante A 1, juez 5, integrante B 5.** El integrante A consideró «inventar» que el asistente
  asumiera que «Cercado de Arequipa» es la zona Cercado, aunque reconoció que en sentido estricto solo puede ser
  esa. Era una **ambigüedad de la rúbrica**.
- **J09 (v1-F4): integrante B 1, juez 5, integrante A 4.** El integrante B declaró que anotó mal: su puntaje es 5.
  Era un **error de transcripción**.

## 2. Ajuste

Se pasó la rúbrica a la **v2**. Ahora aclara que interpretar lo que pide el usuario como un valor válido de una
herramienta no es inventar. Con la rúbrica v2, el integrante A volvió a calificar J10 con **4**. Además, se corrigió
la nota de J09 del integrante B.

## 3. Medición final: `python evaluacion/evals/juez/concordancia.py`

| Par comparado | Exacto | ±1 | Kappa ponderada |
|---|---|---|---|
| integrante_a vs integrante_b | 58 % | 83 % | 0,83 |
| juez vs integrante_a | 42 % | 92 % | 0,84 |
| juez vs integrante_b | 75 % | 100 % | 0,96 |

Ya no quedan desacuerdos de 2 o más puntos. El acuerdo exacto con el integrante A sigue siendo bajo (42 %): el
integrante A califica 1 punto más abajo que el juez (por ejemplo, J03 4 contra 5 y J11 4 contra 5). La kappa
ponderada lo trata como un desacuerdo pequeño.
