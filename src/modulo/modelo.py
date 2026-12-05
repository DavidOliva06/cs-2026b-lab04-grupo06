"""Entidades del flujo HU-01, separadas para que servicio y adaptadores las compartan."""
from __future__ import annotations

from datetime import datetime

PENDIENTE_DE_ENVIO = "PENDIENTE_DE_ENVIO"
ENVIADO = "ENVIADO"

# Región Arequipa aproximada como rectángulo (ISSUE-01). Vive aquí, en la capa más baja, para que el dominio
# (por ejemplo cola_atencion, HU-02) la reutilice sin importar entrada.py; entrada.py la sigue exponiendo.
LATITUD_MIN_AREQUIPA, LATITUD_MAX_AREQUIPA = -17.30, -14.60
LONGITUD_MIN_AREQUIPA, LONGITUD_MAX_AREQUIPA = -75.10, -70.80


def ubicacion_en_arequipa(ubicacion: tuple[float, float]) -> bool:
    latitud, longitud = ubicacion
    return (
        LATITUD_MIN_AREQUIPA <= latitud <= LATITUD_MAX_AREQUIPA
        and LONGITUD_MIN_AREQUIPA <= longitud <= LONGITUD_MAX_AREQUIPA
    )


class Ciudadano:
    def __init__(self, id: str, consentimiento_aceptado: bool = False) -> None:
        self.id = id
        self.consentimiento_aceptado = consentimiento_aceptado

    def puede_reportar(self) -> bool:
        return self.consentimiento_aceptado


class Reporte:
    def __init__(
        self,
        id: str,
        ciudadano_id: str,
        foto: bytes,
        ubicacion: tuple[float, float],
        estado: str = PENDIENTE_DE_ENVIO,
        fecha_envio: datetime | None = None,
    ) -> None:
        self.id = id
        self.ciudadano_id = ciudadano_id
        self.foto = foto
        self.ubicacion = ubicacion
        self.estado = estado
        self.fecha_envio = fecha_envio

    def marcar_enviado(self, fecha: datetime) -> None:
        self.estado = ENVIADO
        self.fecha_envio = fecha