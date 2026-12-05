"""Cola de atención del coordinador (HU-02): reportes ordenados por gravedad y antigüedad.

Regla pura (ADR-001, AGENTS.md): no conoce HTTP, base de datos ni la IA, y la hora actual llega como parámetro.
- Peso: el de RF-03 (`priorizacion.peso`); la cola no tiene otra tabla de pesos.
- Orden jerárquico: más peso primero; a igual peso, el que más espera; después el id.
- Un reporte sin gravedad, o que declara colapso sin foto, va a la sección "por revisar", encima de la cola:
  no se descarta ni se da por leve.
- Un reporte fuera de la región Arequipa (ISSUE-01) no entra a la cola: se muestra aparte, como información.
"""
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
    por_revisar: tuple[EntradaCola, ...]       # sin gravedad o colapso sin foto; del más antiguo al más reciente
    cola: tuple[EntradaCola, ...]              # orden jerárquico (clave_de_orden)
    fuera_de_region: tuple[EntradaCola, ...]   # informativos; del más antiguo al más reciente


def sin_duplicados(reportes: Iterable[ReporteEnCola]) -> list[ReporteEnCola]:
    """Una entrada por id: se queda la de recibido_en más antiguo (empate: la primera de la lista).

    Es la regla de guardar_si_no_existe (ISSUE-02): el primero que llega al servidor se queda y el
    reenvío no cuenta, así que tampoco le cambia la antigüedad.
    """
    elegidos: dict[str, ReporteEnCola] = {}
    for reporte in reportes:
        actual = elegidos.get(reporte.id)
        if actual is None or reporte.recibido_en < actual.recibido_en:
            elegidos[reporte.id] = reporte
    return list(elegidos.values())


def separar_por_region(reportes: Iterable[ReporteEnCola]) -> tuple[list[ReporteEnCola], list[ReporteEnCola]]:
    """(dentro, fuera) según ubicacion_en_arequipa (ISSUE-01)."""
    dentro: list[ReporteEnCola] = []
    fuera: list[ReporteEnCola] = []
    for reporte in reportes:
        (dentro if ubicacion_en_arequipa(reporte.ubicacion) else fuera).append(reporte)
    return dentro, fuera


def requiere_revision(reporte: ReporteEnCola) -> bool:
    """True si la IA no lo clasificó (gravedad None) o si declara colapso sin foto.

    Un colapso sin foto aporta el peso mínimo (RI-02), pero puede ser una persona atrapada que no pudo tomar la
    foto: no se deja detrás de los leves, se revisa primero (spec.md, decisión 9, hallazgo IA-3 del PR).
    """
    c = reporte.clasificado
    return c.gravedad is None or (c.gravedad == "colapso" and not c.tiene_foto)


def inicio_espera(reporte: ReporteEnCola, inicio_evento: datetime) -> datetime:
    """min(max(creado_en, inicio_evento), recibido_en); recibido_en si creado_en es None.

    creado_en viene del reloj del celular y el cliente lo controla: se acota para que nunca sea anterior
    al sismo ni posterior a la recepción en el servidor (decisión 7 de specs/hu-02/plan.md).
    """
    if reporte.creado_en is None:
        return reporte.recibido_en
    return min(max(reporte.creado_en, inicio_evento), reporte.recibido_en)


def clave_de_orden(reporte: ReporteEnCola, inicio_evento: datetime) -> tuple[int, datetime, str]:
    """(-peso, inicio_espera, id): más grave primero, luego más antiguo, luego id."""
    return (-peso(reporte.clasificado), inicio_espera(reporte, inicio_evento), reporte.id)


def _entrada(posicion: int, reporte: ReporteEnCola, ahora: datetime, inicio_evento: datetime) -> EntradaCola:
    espera = int((ahora - inicio_espera(reporte, inicio_evento)).total_seconds() // 60)
    return EntradaCola(
        posicion=posicion,
        id=reporte.id,
        zona=reporte.clasificado.zona,
        ubicacion=reporte.ubicacion,
        gravedad=reporte.clasificado.gravedad or SIN_CLASIFICAR,
        peso=peso(reporte.clasificado),
        minutos_en_espera=max(0, espera),
    )


def _entradas(reportes: list[ReporteEnCola], ahora: datetime, inicio_evento: datetime) -> tuple[EntradaCola, ...]:
    return tuple(_entrada(posicion, r, ahora, inicio_evento) for posicion, r in enumerate(reportes, start=1))


def _exigir_zona_horaria(nombre: str, fecha: datetime) -> None:
    if fecha.tzinfo is None or fecha.utcoffset() is None:
        raise ValueError(f"La fecha {nombre} no tiene zona horaria; todas las fechas de la cola deben tenerla")


def validar_fechas(reportes: list[ReporteEnCola], ahora: datetime, inicio_evento: datetime) -> None:
    """ValueError si alguna fecha no tiene zona horaria (spec.md, decisión 10, hallazgo IA-2 del PR).

    Las horas llegan del celular y del servidor: comparar una con zona y otra sin ella lanzaba TypeError.
    """
    _exigir_zona_horaria("ahora", ahora)
    _exigir_zona_horaria("inicio_evento", inicio_evento)
    for r in reportes:
        _exigir_zona_horaria(f"recibido_en de {r.id}", r.recibido_en)
        if r.creado_en is not None:
            _exigir_zona_horaria(f"creado_en de {r.id}", r.creado_en)


def cola_de_atencion(
    reportes: Iterable[ReporteEnCola], ahora: datetime, inicio_evento: datetime
) -> ColaAtencion:
    """Cola del coordinador: sin_duplicados -> separar_por_region -> "por revisar" y la cola jerárquica.

    `inicio_evento` es la hora del sismo: acota la espera de cada reporte (inicio_espera).
    Un reporte fuera de Arequipa va a `fuera_de_region` aunque no tenga gravedad.
    Todas las fechas deben tener zona horaria (validar_fechas).
    """
    reportes = list(reportes)
    validar_fechas(reportes, ahora, inicio_evento)
    dentro, fuera = separar_por_region(sin_duplicados(reportes))

    def por_antiguedad(grupo: Iterable[ReporteEnCola]) -> list[ReporteEnCola]:
        return sorted(grupo, key=lambda r: (inicio_espera(r, inicio_evento), r.id))

    por_revisar = por_antiguedad(r for r in dentro if requiere_revision(r))
    en_cola = sorted(
        (r for r in dentro if not requiere_revision(r)), key=lambda r: clave_de_orden(r, inicio_evento)
    )
    return ColaAtencion(
        por_revisar=_entradas(por_revisar, ahora, inicio_evento),
        cola=_entradas(en_cola, ahora, inicio_evento),
        fuera_de_region=_entradas(por_antiguedad(fuera), ahora, inicio_evento),
    )
