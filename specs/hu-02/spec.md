# HU-02: Cola de reportes ordenada por gravedad y antigüedad

## Historia

**Como** coordinador de Defensa Civil
**quiero** ver la cola de reportes ordenada por gravedad y antigüedad
**para** atender primero los más graves y, entre los de igual gravedad, los que llevan más tiempo esperando.

## Definiciones

- **Peso de un reporte**: el que calcula `modulo.priorizacion.peso` (RF-03) con `PESOS`:
  leve = 1, moderado = 2, grave = 4, **colapso = 8**. Un reporte **sin foto** aporta el peso mínimo (1, ISSUE-03).
  Esta historia cambia colapso de 4 a 8 (decisión del 2026-12-05: un colapso siempre va antes que un grave).
- **Orden jerárquico**: primero el peso; solo a igual peso decide la antigüedad. Un reporte de menor gravedad nunca
  pasa a uno de mayor gravedad, por mucho que espere.
- **Antigüedad**: tiempo desde el **inicio de la espera** hasta la hora actual (`ahora`), que se recibe como parámetro.
  El inicio de la espera es la hora de creación en el celular (`creado_en`), **acotada** entre la hora del sismo
  (`inicio_evento`, también parámetro) y la hora en que el servidor recibió el reporte (`recibido_en`):
  `inicio_espera = min(max(creado_en, inicio_evento), recibido_en)`. Si el celular no envió `creado_en`, se usa
  `recibido_en`. Así, quien reportó sin señal conserva su lugar, y un reloj manipulado no puede adelantar la espera
  antes del sismo ni atrasarla después de la recepción.
- **Duplicado**: dos registros con el mismo `id` de reporte (reenvío tras una confirmación perdida, ISSUE-02).
  Dos reportes con `id` distinto son casos distintos, aunque vengan del mismo dispositivo y la misma zona.
- **Por revisar**: reporte sin gravedad (la IA no lo pudo clasificar) o que declara colapso sin foto (decisión 9,
  revisión del PR). No entra al orden por peso: va a una sección
  propia que se muestra **encima** de la cola, del más antiguo al más reciente.
- **Región válida**: la de `ubicacion_en_arequipa` (ISSUE-01): latitud entre −17,30 y −14,60 y longitud entre
  −75,10 y −70,80, bordes incluidos. Los reportes fuera de la región no entran a la cola, pero se muestran en una
  sección informativa "Fuera de Arequipa", del más antiguo al más reciente.

La vista tiene tres secciones: **Por revisar**, **Cola** y **Fuera de Arequipa**.
En todos los escenarios, `ahora` = 2026-12-05 10:00 (UTC−5), `inicio_evento` (hora del sismo) = 2026-12-05 03:30
(UTC−5) y los reportes tienen foto salvo que se diga otra cosa. Si un escenario no indica `creado_en`, el celular no
la envió y la espera cuenta desde `recibido_en`.

## Criterios de aceptación

```gherkin
# language: es
Característica: Cola de atención de reportes para el coordinador

  Escenario: Los reportes más graves van primero y un colapso va antes que un grave
    Dado los reportes recibidos en Arequipa
      | id  | zona           | dispositivo | gravedad | recibido_en      | ubicacion          |
      | R-1 | Cercado        | d-1         | leve     | 2026-12-05 08:00 | -16.3989, -71.5350 |
      | R-2 | Yanahuara      | d-2         | grave    | 2026-12-05 09:30 | -16.3890, -71.5450 |
      | R-3 | Cayma          | d-3         | moderado | 2026-12-05 09:00 | -16.3700, -71.5480 |
      | R-6 | Cerro Colorado | d-6         | colapso  | 2026-12-05 09:55 | -16.3730, -71.5600 |
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-6, R-2, R-3, R-1
    Y los pesos mostrados son 8, 4, 2 y 1

  Escenario: A igual gravedad, primero el que lleva más tiempo esperando
    Dado los reportes recibidos en Arequipa
      | id  | zona       | dispositivo | gravedad | recibido_en      | ubicacion          |
      | R-4 | Paucarpata | d-4         | grave    | 2026-12-05 09:50 | -16.4290, -71.4920 |
      | R-5 | Miraflores | d-5         | grave    | 2026-12-05 08:10 | -16.3950, -71.5200 |
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-5, R-4
    Y los minutos en espera son 110 y 10

  Escenario: La espera no hace que un reporte menos grave pase a uno más grave
    Dado el reporte R-50 leve en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 04:00
    Y el reporte R-51 moderado en Cayma (-16.3700, -71.5480) recibido el 2026-12-05 09:59
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-51, R-50
    Y los minutos en espera son 1 y 360

  Escenario: Empate en gravedad y en hora de recepción se resuelve por id
    Dado los reportes recibidos en Arequipa
      | id   | zona    | dispositivo | gravedad | recibido_en      | ubicacion          |
      | R-11 | Cercado | d-11        | moderado | 2026-12-05 09:00 | -16.3989, -71.5350 |
      | R-10 | Cercado | d-10        | moderado | 2026-12-05 09:00 | -16.3989, -71.5350 |
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-10, R-11
    Y pedir la cola otra vez con los mismos datos y la misma hora devuelve exactamente el mismo resultado

  # --- Antigüedad con reportes creados sin señal -------------------------------

  Escenario: Un reporte creado sin señal conserva el tiempo que esperó en el celular
    Dado los reportes recibidos en Arequipa
      | id   | zona    | dispositivo | gravedad | creado_en        | recibido_en      | ubicacion          |
      | R-60 | Cayma   | d-60        | grave    | 2026-12-05 07:00 | 2026-12-05 09:00 | -16.3700, -71.5480 |
      | R-61 | Cercado | d-61        | grave    | 2026-12-05 08:00 | 2026-12-05 08:00 | -16.3989, -71.5350 |
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-60, R-61
    Y los minutos en espera son 180 y 120

  # --- Caso borde: reportes duplicados ---------------------------------------

  Escenario: Un reporte reenviado aparece una sola vez y conserva su antigüedad
    Dado el reporte R-7 grave en Yanahuara (-16.3890, -71.5450) recibido el 2026-12-05 08:00
    Y el mismo reporte R-7 recibido otra vez el 2026-12-05 09:40 porque se perdió la confirmación
    Y el reporte R-8 grave en Cayma (-16.3700, -71.5480) recibido el 2026-12-05 09:00
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-7, R-8
    Y R-7 aparece una sola vez, con 120 minutos en espera

  Escenario: Dos reportes distintos desde el mismo dispositivo son casos distintos
    Dado el reporte R-12 moderado del dispositivo d-9 en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 09:10
    Y el reporte R-13 grave del mismo dispositivo d-9 en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 09:20
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-13, R-12

  # --- Caso borde: coordenadas fuera de Arequipa -----------------------------

  Esquema del escenario: Un reporte fuera de Arequipa no entra a la cola, pero el coordinador lo ve aparte
    Dado el reporte R-20 colapso recibido el 2026-12-05 07:00 en <latitud>, <longitud> (<lugar>)
    Y el reporte R-21 leve en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 09:00
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es <cola>
    Y la sección "Fuera de Arequipa" es <fuera>

    Ejemplos:
      | lugar                              | latitud  | longitud | cola       | fuera   |
      | Lima                               | -12.0464 | -77.0428 | R-21       | R-20    |
      | Cusco                              | -13.5320 | -71.9675 | R-21       | R-20    |
      | Tacna                              | -18.0146 | -70.2536 | R-21       | R-20    |
      | Arequipa con los signos invertidos | 16.3989  | 71.5350  | R-21       | R-20    |
      | Mollendo (Islay)                   | -17.0280 | -71.6950 | R-20, R-21 | (vacía) |
      | Borde sur exacto de la región      | -17.30   | -71.5350 | R-20, R-21 | (vacía) |

  # --- Seguridad ---------------------------------------------------------------

  # Cambiado el 2026-12-05 en la revisión del PR (hallazgo IA-3, docs/lab12/revision-pr.md): un colapso sin foto
  # puede ser una persona atrapada que no pudo tomar la foto; ya no queda detrás de los leves, va a revisión.
  Escenario: Un reporte sin foto no se adelanta a un daño verificado, pero un colapso sin foto se revisa primero (RI-02)
    Dado el reporte R-30 sin foto que declara "colapso" en Cayma (-16.3700, -71.5480) recibido el 2026-12-05 07:00
    Y el reporte R-32 sin foto que declara "grave" en Cayma (-16.3700, -71.5480) recibido el 2026-12-05 08:00
    Y el reporte R-31 moderado con foto en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 09:45
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la sección "Por revisar" es R-30, con gravedad "colapso" y peso 1
    Y la cola es R-31, R-32
    Y el peso de R-32 es 1

  Escenario: Un reloj del celular manipulado no da ventaja fuera de los límites
    Dado los reportes recibidos en Arequipa
      | id   | zona      | dispositivo | gravedad | creado_en        | recibido_en      | ubicacion          |
      | R-62 | Cercado   | d-62        | leve     | 2020-01-01 00:00 | 2026-12-05 09:50 | -16.3989, -71.5350 |
      | R-63 | Yanahuara | d-63        | grave    |                  | 2026-12-05 09:50 | -16.3890, -71.5450 |
      | R-64 | Cayma     | d-64        | moderado | 2026-12-05 12:00 | 2026-12-05 09:00 | -16.3700, -71.5480 |
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la cola es R-63, R-64, R-62
    Y los minutos en espera son 10, 60 y 390
    # R-62 atrasó el reloj a 2020: su espera se corta en la hora del sismo (03:30) y, por ser leve, no pasa a nadie.
    # R-64 adelantó el reloj: su espera nunca empieza después de recibido_en.

  # Agregado el 2026-12-05 en la revisión del PR (hallazgo IA-2): mezclar fechas con y sin zona horaria tumbaba la cola
  # con un TypeError. Las horas vienen del celular y del servidor; se exige zona horaria en todas.
  Esquema del escenario: Una fecha sin zona horaria se rechaza con un mensaje claro
    Dado el reporte R-70 grave en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 09:00
    Pero <campo> no tiene zona horaria
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces se rechaza con ValueError, y el mensaje nombra la zona horaria y <dónde>

    Ejemplos:
      | campo                          | dónde        |
      | la hora de recepción de R-70   | R-70         |
      | la hora de creación de R-70    | R-70         |
      | la hora actual (ahora)         | ahora        |
      | la hora del sismo              | inicio_evento |

  Escenario: Un reporte que la IA no pudo clasificar se marca para revisión, encima de la cola
    Dado el reporte R-40 con foto y sin gravedad en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 08:00
    Y el reporte R-41 leve en Cercado (-16.3989, -71.5350) recibido el 2026-12-05 09:00
    Y el reporte R-42 colapso en Cayma (-16.3700, -71.5480) recibido el 2026-12-05 09:30
    Cuando el coordinador pide la cola de atención a las 2026-12-05 10:00
    Entonces la sección "Por revisar" es R-40, con gravedad "sin clasificar" y 120 minutos en espera
    Y la cola es R-42, R-41
    Y ninguna entrada de ninguna sección dice que la construcción es "segura" o "habitable"
```

## Fuera de alcance

- Quitar de la cola los reportes ya atendidos, verificados o rechazados: quien llama pasa solo los pendientes de atención
  (`CicloReporte` de `estados.py` aún no está conectado al flujo, ADR-005).
- Agrupar o descartar reportes distintos de un mismo dispositivo, excluir dispositivos sospechosos y el límite de
  10 reportes en 10 min (ADR-008): eso es de la ingesta y del puntaje de zona (T11).
- Subir la prioridad de un reporte con el paso del tiempo ("envejecimiento"): el sistema es jerárquico por decisión.
- Clasificar la gravedad (la sugiere `modulo.ia`; la ingesta y la cola nunca llaman a la IA, ADR-001), y el flujo
  con el que un humano asigna la gravedad a un reporte "por revisar".
- Que la PWA envíe `creado_en` y que la ingesta lo guarde (cambio de la HU-01, otra historia). Mientras no llegue,
  `creado_en` es None y la espera cuenta desde `recibido_en`.
- Registrar la hora del sismo (`inicio_evento`): la cola la recibe ya definida.
- Persistencia, endpoint HTTP, paginación y la vista del panel o del mapa (ADR-007).
- Asignar brigadas (RF-04, ADR-004).
- Decidir si una construcción es segura o habitable: solo lo decide un evaluador en sitio.
