"""Cola de atención del coordinador (HU-02): reportes ordenados por gravedad y antigüedad.

Regla pura (ADR-001, AGENTS.md): no conoce HTTP, base de datos ni la IA, y la hora actual llega como parámetro.
- Peso: el de RF-03 (`priorizacion.peso`); la cola no tiene otra tabla de pesos.
- Orden jerárquico: más peso primero; a igual peso, el que más espera; después el id.
- Un reporte sin gravedad va a la sección "por revisar", encima de la cola: no se descarta ni se da por leve.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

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


def requiere_revision(reporte: ReporteEnCola) -> bool:
    """True si la IA no lo clasificó (gravedad None)."""
    return reporte.clasificado.gravedad is None


def clave_de_orden(reporte: ReporteEnCola) -> tuple[int, datetime, str]:
    """(-peso, recibido_en, id): más grave primero, luego más antiguo, luego id."""
    return (-peso(reporte.clasificado), reporte.recibido_en, reporte.id)


def _entrada(posicion: int, reporte: ReporteEnCola, ahora: datetime) -> EntradaCola:
    espera = int((ahora - reporte.recibido_en).total_seconds() // 60)
    return EntradaCola(
        posicion=posicion,
        id=reporte.id,
        zona=reporte.clasificado.zona,
        ubicacion=reporte.ubicacion,
        gravedad=reporte.clasificado.gravedad or SIN_CLASIFICAR,
        peso=peso(reporte.clasificado),
        minutos_en_espera=max(0, espera),
    )


def _entradas(reportes: list[ReporteEnCola], ahora: datetime) -> tuple[EntradaCola, ...]:
    return tuple(_entrada(posicion, r, ahora) for posicion, r in enumerate(reportes, start=1))


def cola_de_atencion(
    reportes: Iterable[ReporteEnCola], ahora: datetime, inicio_evento: datetime
) -> ColaAtencion:
    """Cola del coordinador: "por revisar" (sin gravedad) y la cola jerárquica.

    `inicio_evento` (hora del sismo) acota la espera desde T3; todavía no se usa.
    """
    pendientes = list(reportes)
    por_revisar = sorted((r for r in pendientes if requiere_revision(r)), key=lambda r: (r.recibido_en, r.id))
    en_cola = sorted((r for r in pendientes if not requiere_revision(r)), key=clave_de_orden)
    return ColaAtencion(
        por_revisar=_entradas(por_revisar, ahora),
        cola=_entradas(en_cola, ahora),
        fuera_de_region=(),
    )
