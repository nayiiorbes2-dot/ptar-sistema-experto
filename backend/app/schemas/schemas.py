from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


# ---------- Auth ----------
class UsuarioCreate(BaseModel):
    nombre: str
    email: EmailStr
    password: str
    rol: str  # admin | operador | consultor


class UsuarioOut(BaseModel):
    id: int
    nombre: str
    email: str
    rol: str
    activo: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Análisis ----------
class AnalisisInput(BaseModel):
    PH: float
    TURBIDEZ: float
    SST: float
    SDT: float
    HIERRO: float
    observaciones: Optional[str] = None


class ClasificacionOut(BaseModel):
    variable: str
    valor: float
    nivel: str
    peso: int
    etiqueta_escala: Optional[str] = None


class ReglaActivadaOut(BaseModel):
    tipo: str
    codigo: str
    descripcion: str
    tipo_producto: str
    producto: Optional[str] = None
    peso: int
    es_dominante: bool


class ResultadoOut(BaseModel):
    coagulante: Optional[str] = None
    floculante: Optional[str] = None
    oxidante: Optional[str] = None
    requiere_ajuste_ph: bool
    regulador_ph: Optional[str] = None
    justificacion: str
    nivel_confianza: str
    ph_dominante: bool
    variables_activadoras: list[str]


class AnalisisOut(BaseModel):
    id: int
    fecha_hora: datetime
    usuario: str
    clasificaciones: list[ClasificacionOut]
    reglas_activadas: list[ReglaActivadaOut]
    resultado: ResultadoOut

    class Config:
        from_attributes = True


class AnalisisResumenOut(BaseModel):
    id: int
    fecha_hora: datetime
    usuario: str
    coagulante: Optional[str]
    floculante: Optional[str]
    oxidante: Optional[str]
    nivel_confianza: str

    class Config:
        from_attributes = True


# ---------- Dashboard ----------
class DashboardOut(BaseModel):
    total_analisis: int
    tratamientos_mas_recomendados: dict[str, dict[str, int]]  # {tipo_producto: {producto: count}}
    variables_promedio: dict[str, float]
    confianza_distribucion: dict[str, int]
