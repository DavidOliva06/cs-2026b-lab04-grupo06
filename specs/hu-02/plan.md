# Plan HU-02: cola de atención ordenada por gravedad y antigüedad

## Decisiones aprobadas (2026-12-05)

| # | Decisión | Efecto en el plan |
|---|---|---|
| 1 | `ubicacion_en_arequipa` se mueve a `modelo.py` (opción A). | T6. `entrada.py` la reexporta con el mismo nombre. |
| 2 | Colapso pesa más que grave: `PESOS["colapso"]` pasa de 4 a 8. | T4. Cambia también el puntaje de zona de RF-03 (ver riesgos). |
| 3 | Un reporte sin gravedad va a la sección "Por revisar", encima de la cola. | `ColaAtencion.por_revisar`. |
| 4 | Reportes con `id` distinto del mismo dispositivo son casos distintos. | Solo se deduplica por `id`. |
| 5 | Orden jerárquico: la gravedad manda, la antigüedad solo desempata. | `clave_de_orden`, sin envejecimiento. |
| 6 | Los reportes fuera de Arequipa se muestran aparte. | `ColaAtencion.fuera_de_region`. |
| 7 | La espera cuenta desde `creado_en` (celular) acotada a [`inicio_evento`, `recibido_en`]. | `inicio_espera`, parámetro `inicio_evento`. Ver "Antigüedad". |
| 8 | Atendidos, verificados y rechazados: fuera de alcance. | Quien llama pasa solo pendientes. |
| 9 | (Revisión del PR, IA-3) Un reporte **sin foto que declara colapso** va a "Por revisar" con peso 1; los demás sin foto siguen en la cola con peso 1 (RI-02). | `requiere_revision`. T9. |
| 10 | (Revisión del PR, IA-2) Todas las fechas (`ahora`, `inicio_evento`, `recibido_en`, `creado_en`) deben tener zona horaria; si no, `ValueError` con el campo y el id. | Validación al inicio de `cola_de_atencion`. T10. |

## Qué se crea y qué se cambia

| Archivo | Cambio | Por qué ahí |
|---|---|---|
| `src/modulo/cola_atencion.py` (nuevo) | Regla pura de la cola: dedup por id, separación por región y por revisión, orden jerárquico. | Es dominio del módulo de priorización (ADR-001), igual que `priorizacion.py`: no es parte del flujo de ingesta HU-01, así que no entra en las capas de ADR-005 ni conoce HTTP, PostgreSQL ni la IA. |
| `src/modulo/priorizacion.py` | `PESOS["colapso"] = 8` y docstring "1, 2, 4 y 8". | Es el único lugar de la tabla de pesos (AGENTS.md §2): la cola no define otra. |
| `docs/architecture/add/iteracion-3.md` | El supuesto "Suma de pesos por gravedad (1, 2 y 4)" pasa a "(1, 2, 4 y 8)", con la fecha y el motivo. | Es la fuente del supuesto que cita `priorizacion.py`. |
| `src/modulo/modelo.py` | Recibe `ubicacion_en_arequipa` y sus 4 constantes, movidas desde `entrada.py`. | `entrada.py` es la capa superior e importa `externos`; si la cola la importara desde ahí, un módulo de dominio dependería (indirectamente) de servicios externos, contra AGENTS.md §3. `modelo` es la capa más baja y no importa nada del proyecto. |
| `src/modulo/entrada.py` | Importa `ubicacion_en_arequipa` y las constantes desde `.modelo` (las sigue exponiendo con el mismo nombre). | Mantiene intactos `tests/test_issue_01.py` y `agentes/mcp/servidor_mcp/sismoreporta_mcp.py`, que hacen `from modulo.entrada import ubicacion_en_arequipa`. Refactor sin cambio de comportamiento. |
| `.importlinter` | Contrato nuevo `hu02-cola-dominio-puro` (forbidden, sin imports indirectos). | Fitness function estructural de que la cola no depende de infraestructura, ingesta ni IA. |
| `tests/test_hu_02.py` (nuevo) | Una prueba (o un `parametrize`) por escenario de `spec.md`. | Archivo de pruebas de la historia. |

Dependencias de `cola_atencion.py`: `modulo.priorizacion` y `modulo.modelo` (ninguno importa `externos`,
`modulo.adaptadores`, `modulo.entrada` ni `modulo.ia`). Biblioteca estándar: `__future__`, `collections`,
`dataclasses`, `datetime` (todas en `calidad/dependencias_aprobadas.txt`).

## Qué se reutiliza (no se reimplementa)

| Regla | Dónde está | Cómo se usa |
|---|---|---|
| Pesos por gravedad, sin foto = peso mínimo | `PESOS`, `PESO_MINIMO` y `peso(reporte: ReporteClasificado)` en `src/modulo/priorizacion.py` | La cola llama a `peso(r.clasificado)`; el único cambio de pesos se hace en `PESOS`. |
| Datos de clasificación de un reporte (zona, dispositivo, gravedad, foto) | `ReporteClasificado` en `src/modulo/priorizacion.py` | `ReporteEnCola` lo compone (campo `clasificado`) en vez de repetir los campos. |
| Región válida | `ubicacion_en_arequipa` y `LATITUD_*`/`LONGITUD_*_AREQUIPA` (hoy en `src/modulo/entrada.py`; en T6 pasan a `src/modulo/modelo.py`) | Separa la cola de la sección "Fuera de Arequipa". |
| Deduplicación por id | Regla de `guardar_si_no_existe` (`AdaptadorPostgres`/`AdaptadorMemoriaServidor` en `src/modulo/adaptadores.py`): el primero que llega se queda, el repetido no cuenta | La cola conserva la recepción más antigua de cada id. Se reutiliza **la regla**, no el adaptador (la cola no puede importar `adaptadores`). |
| Niveles de gravedad | `GRAVEDADES` en `src/modulo/ia/puerto.py` | La cola **no** lo importa (ADR-001: dominio no importa `modulo.ia`). Una prueba comprueba `set(PESOS) == set(GRAVEDADES)`. |

## Qué NO se debe hacer

- No importar `modulo.entrada`, `modulo.adaptadores`, `modulo.fabrica`, `modulo.servicio`, `externos` ni `modulo.ia`
  desde `cola_atencion.py`.
- No llamar a `datetime.now()`: la hora actual llega como parámetro `ahora` y la del sismo como `inicio_evento`.
- No usar `creado_en` sin acotarlo: es un dato del celular y el cliente lo controla.
- No crear otra tabla de pesos ni otro orden de gravedades dentro de la cola; no copiar el rectángulo de Arequipa.
- No descartar un reporte porque `gravedad is None`: pendiente de revisión no significa "sin daño".
- No borrar los reportes fuera de Arequipa del resultado: van a `fuera_de_region`.
- No escribir "segura" ni "habitable" en ninguna etiqueta o texto de la cola.
- No modificar `tests/test_issue_*.py`, `tests/test_fitness.py` ni nada en `agentes/`.
- No agregar dependencias.

## Firmas públicas (`src/modulo/cola_atencion.py`)

```python
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from .modelo import ubicacion_en_arequipa
from .priorizacion import ReporteClasificado, peso

SIN_CLASIFICAR = "sin clasificar"


@dataclass(frozen=True)
class ReporteEnCola:
    id: str
    clasificado: ReporteClasificado        # zona, dispositivo, gravedad (None = sin clasificar), tiene_foto
    ubicacion: tuple[float, float]         # (latitud, longitud)
    recibido_en: datetime                  # hora de recepción en el servidor
    creado_en: datetime | None = None      # hora del celular (no confiable); None si la PWA no la envió


@dataclass(frozen=True)
class EntradaCola:
    posicion: int                          # 1, 2, 3, ... dentro de su sección
    id: str
    zona: str
    ubicacion: tuple[float, float]
    gravedad: str                          # la gravedad, o SIN_CLASIFICAR si es None
    peso: int
    minutos_en_espera: int                 # enteros, redondeados hacia abajo, mínimo 0


@dataclass(frozen=True)
class ColaAtencion:
    por_revisar: tuple[EntradaCola, ...]       # sin gravedad; del más antiguo al más reciente
    cola: tuple[EntradaCola, ...]              # orden jerárquico (clave_de_orden)
    fuera_de_region: tuple[EntradaCola, ...]   # informativos; del más antiguo al más reciente


def sin_duplicados(reportes: Iterable[ReporteEnCola]) -> list[ReporteEnCola]:
    """Una entrada por id: se queda la de recibido_en más antiguo (empate: la primera de la lista)."""


def separar_por_region(reportes: Iterable[ReporteEnCola]) -> tuple[list[ReporteEnCola], list[ReporteEnCola]]:
    """(dentro, fuera) según ubicacion_en_arequipa (ISSUE-01)."""


def requiere_revision(reporte: ReporteEnCola) -> bool:
    """True si la IA no lo clasificó (gravedad None)."""


def inicio_espera(reporte: ReporteEnCola, inicio_evento: datetime) -> datetime:
    """min(max(creado_en, inicio_evento), recibido_en); recibido_en si creado_en es None."""


def clave_de_orden(reporte: ReporteEnCola, inicio_evento: datetime) -> tuple[int, datetime, str]:
    """(-peso, inicio_espera, id): más grave primero, luego más antiguo, luego id."""


def cola_de_atencion(
    reportes: Iterable[ReporteEnCola], ahora: datetime, inicio_evento: datetime
) -> ColaAtencion:
    """sin_duplicados -> separar_por_region -> requiere_revision -> ordenar -> ColaAtencion."""
```

Notas:
- Orden de los pasos: primero `sin_duplicados` y después la región (un id repetido se juzga por su primera
  recepción, que es la que guardó la ingesta). Un reporte fuera de Arequipa va a `fuera_de_region` aunque no
  tenga gravedad.
- La deduplicación usa `recibido_en` (lo que guardó la ingesta), no `creado_en`.
- `minutos_en_espera = max(0, int((ahora - inicio_espera).total_seconds() // 60))`. "Por revisar" y "Fuera de
  Arequipa" también se ordenan por `inicio_espera`. Todas las horas deben tener zona horaria (si se mezclan,
  Python lanza `TypeError` y se deja así).
- Cada función con complejidad ≤ B (radon): se logra separando los pasos.

## Riesgos del cambio de pesos (decisión 2)

- `puntajes` y `zonas_priorizadas` también cambian: una zona con un colapso suma 8 en vez de 4. Es el efecto
  buscado, pero cambia el ranking de RF-03 y lo que devuelve la herramienta `prioridades` del servidor MCP.
- `tests/test_issue_03.py` no usa colapso y sigue igual.
- **Corrección (T4):** este plan decía que `agentes/mcp/pruebas/test_servidor_mcp.py` calcula lo esperado con
  `puntajes`. Solo una prueba lo hace; otras dos tenían escrito el orden `Cercado, Paucarpata, Cayma` y fallaron
  con colapso = 8 (ahora Yanahuara es tercera, con 12). El humano autorizó actualizarlas, junto con los textos
  "colapso 4" de `sismoreporta_mcp.py` y `diseno/catalogo-mcp.md`. La evidencia ya grabada del Lab 11
  (Cercado 15) no se toca: es un registro histórico.
- S2 (ADR-008) se volvió a comprobar con el atacante declarando siempre colapso: T9 + T11 sigue con 0 zonas
  alteradas (nota en `docs/architecture/add/iteracion-3.md`).

## Antigüedad (decisión 7, aprobada el 2026-12-05)

```python
inicio_espera = min(max(creado_en, inicio_evento), recibido_en)   # creado_en None -> recibido_en
```

- Quien reportó sin señal conserva el tiempo que esperó en el celular (RF-01, offline-first).
- Un reloj adelantado no da ventaja: la espera nunca empieza después de `recibido_en`.
- Un reloj atrasado se corta en la hora del sismo: ningún reporte es anterior al evento.
- **Riesgo residual aceptado:** quien atrasa su reloj puede quedar primero **dentro de su misma gravedad**, nunca
  por encima de otra (orden jerárquico). Además necesita una foto clasificada con esa gravedad y sigue sujeto al
  límite por dispositivo de ADR-008.
- Que la PWA envíe `creado_en` es un cambio de la ingesta HU-01 y queda para otra historia; mientras no llegue,
  `creado_en` es None y se usa `recibido_en`.

## Pruebas

- Archivo: `tests/test_hu_02.py`. Datos ficticios (ids `R-n`, dispositivos `d-n`), `ahora = 2026-12-05 10:00 UTC−5`,
  `inicio_evento = 2026-12-05 03:30 UTC−5`.
- Una prueba por escenario de `spec.md`; el esquema de "fuera de Arequipa" con `pytest.mark.parametrize`.
- Pruebas extra: `set(PESOS) == set(GRAVEDADES)` y `PESOS["colapso"] > PESOS["grave"]` (las pruebas sí pueden
  importar `modulo.ia`).

## Compuertas

```bash
python calidad/verificar.py modulo.cola_atencion tests/test_hu_02.py
```

Para T4 (pesos) y T6 (refactor de la región), además de la suite completa:

```bash
python calidad/verificar.py modulo.priorizacion tests/test_issue_03.py tests/test_hu_02.py
python calidad/verificar.py modulo.modelo
python -m pytest -q
```

Contratos de dependencias (T8), en Windows:

```powershell
$env:PYTHONPATH="src;src/modulo"; $env:PYTHONUTF8="1"; lint-imports
```

Contrato propuesto para `.importlinter`:

```ini
[importlinter:contract:hu02-cola-dominio-puro]
name = HU-02: la cola de atención es dominio puro; no conoce infraestructura, ingesta ni IA
type = forbidden
source_modules =
    modulo.cola_atencion
forbidden_modules =
    externos
    modulo.entrada
    modulo.adaptadores
    modulo.fabrica
    modulo.servicio
    modulo.ia
```
