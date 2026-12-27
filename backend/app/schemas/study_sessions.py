"""Entradas de la API de sesiones del estudio."""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

CODIGO_PARTICIPANTE = r"^P\d{2}$"


class ParticipantIn(BaseModel):
    codigo: str = Field(..., pattern=CODIGO_PARTICIPANTE, description="P01 a P10")
    perfil: Literal["operador", "oficial"]
    grado: Optional[str] = Field(None, max_length=40)
    usuario: Optional[str] = Field(None, max_length=120, description="Usuario de la plataforma para el postest")


class ParticipantUserIn(BaseModel):
    usuario: str = Field(..., min_length=1, max_length=120)


class SessionIn(BaseModel):
    template_id: int
    fase: Literal["pretest", "postest"]
    participante_codigo: str = Field(..., pattern=CODIGO_PARTICIPANTE)
    oficial_codigo: Optional[str] = Field(None, pattern=CODIGO_PARTICIPANTE)
    modo_captura: Literal["manual", "sistema"]
    demo: bool = False
    notas: Optional[str] = Field(None, max_length=1000)

    @model_validator(mode="after")
    def _modo_segun_fase(self) -> "SessionIn":
        # Pretest: el observador transcribe las fichas de papel. Postest: el propio sistema cronometra.
        if self.fase == "pretest" and self.modo_captura != "manual":
            raise ValueError("el pretest se captura en modo manual (fichas)")
        if self.fase == "postest" and self.modo_captura != "sistema":
            raise ValueError("el postest se ejecuta en modo sistema")
        return self


class FinishTaskIn(BaseModel):
    """Fin de una tarea del postest. Una tarea incompleta exige motivo."""
    incompleta: bool = False
    motivo: Optional[str] = Field(None, max_length=500)
    artefactos: list[str] = Field(default_factory=list, max_length=50,
                                  description="IDs de los objetos creados o seleccionados en el sistema")
    respuesta: Optional[str] = Field(None, max_length=200, description="Respuesta de una consulta")

    @model_validator(mode="after")
    def _motivo_si_incompleta(self) -> "FinishTaskIn":
        if self.incompleta and not (self.motivo and len(self.motivo.strip()) >= 5):
            raise ValueError("una tarea incompleta exige un motivo de al menos 5 caracteres")
        return self


class VoidIn(BaseModel):
    motivo: str = Field(..., min_length=5, max_length=500)


class ManualTaskIn(BaseModel):
    orden: int = Field(..., ge=1)
    inicio: datetime
    fin: datetime
    correcta: bool

    @model_validator(mode="after")
    def _fin_posterior(self) -> "ManualTaskIn":
        if self.fin.replace(tzinfo=None) <= self.inicio.replace(tzinfo=None):
            raise ValueError("la hora de fin debe ser posterior a la de inicio")
        return self


class ManualRecordIn(BaseModel):
    clave: str = Field(..., min_length=1, max_length=20)
    integrado: bool


class ManualInfoIn(BaseModel):
    clave: str = Field(..., min_length=1, max_length=20)
    # None = la información no estuvo disponible nunca.
    minuto_disponible: Optional[float] = Field(None, ge=0, le=100000)


class ManualCaptureIn(BaseModel):
    """Fichas completas de una sesión de pretest. Debe cubrir todas las tareas, registros e informaciones."""
    tareas: list[ManualTaskIn]
    registros: list[ManualRecordIn]
    informaciones: list[ManualInfoIn]


class OverrideTareaIn(BaseModel):
    """Corrección del observador sobre la evaluación de una tarea. El motivo es obligatorio."""
    correcta_final: bool
    motivo: str = Field(..., min_length=5, max_length=500)


class OverrideInfoIn(BaseModel):
    """Corrección del observador sobre una información de F-03. El motivo es obligatorio."""
    a_tiempo: bool
    motivo: str = Field(..., min_length=5, max_length=500)


class OverrideRegistroIn(BaseModel):
    """Corrección del observador sobre la integración de un registro de F-02. El motivo es obligatorio."""
    integrado_final: bool
    motivo: str = Field(..., min_length=5, max_length=500)
