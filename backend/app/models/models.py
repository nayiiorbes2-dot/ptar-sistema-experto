from sqlalchemy import (
    Column, Integer, String, Numeric, Boolean, ForeignKey, TIMESTAMP, Text, func, UniqueConstraint, CheckConstraint
)
from sqlalchemy.orm import relationship
from app.core.config import Base


class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True)
    nombre = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(String(20), nullable=False)
    activo = Column(Boolean, default=True)
    creado_en = Column(TIMESTAMP, server_default=func.now())

    __table_args__ = (CheckConstraint("rol IN ('admin','operador','consultor')"),)


class Variable(Base):
    __tablename__ = "variables"
    id = Column(Integer, primary_key=True)
    codigo = Column(String(30), unique=True, nullable=False)
    nombre = Column(String(100), nullable=False)
    unidad = Column(String(20))
    orden_prioridad = Column(Integer, nullable=False)
    activo = Column(Boolean, default=True)

    rangos = relationship("RangoClasificacion", back_populates="variable")


class RangoClasificacion(Base):
    __tablename__ = "rangos_clasificacion"
    id = Column(Integer, primary_key=True)
    variable_id = Column(Integer, ForeignKey("variables.id"), nullable=False)
    nivel = Column(String(20), nullable=False)
    valor_min = Column(Numeric(10, 3))
    valor_max = Column(Numeric(10, 3))
    peso = Column(Integer, nullable=False)
    etiqueta_escala = Column(String(20))

    variable = relationship("Variable", back_populates="rangos")

    __table_args__ = (
        UniqueConstraint("variable_id", "nivel"),
        CheckConstraint("peso BETWEEN 1 AND 5"),
    )


class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True)
    nombre = Column(String(100), unique=True, nullable=False)
    tipo = Column(String(20), nullable=False)
    descripcion = Column(Text)

    __table_args__ = (
        CheckConstraint("tipo IN ('coagulante','floculante','oxidante','regulador_ph')"),
    )


class ReglaIndividual(Base):
    __tablename__ = "reglas_individuales"
    id = Column(Integer, primary_key=True)
    rango_id = Column(Integer, ForeignKey("rangos_clasificacion.id"), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"))
    tipo_producto = Column(String(20), nullable=False)
    es_opcional = Column(Boolean, default=False)
    aplica = Column(Boolean, default=True)

    rango = relationship("RangoClasificacion")
    producto = relationship("Producto")


class ReglaCombinacion(Base):
    __tablename__ = "reglas_combinacion"
    id = Column(Integer, primary_key=True)
    codigo = Column(String(50), unique=True, nullable=False)
    descripcion = Column(Text, nullable=False)
    tipo_producto = Column(String(20), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"))
    peso = Column(Integer, nullable=False)
    es_dominante = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)

    producto = relationship("Producto")
    condiciones = relationship("ReglaCombinacionCondicion", back_populates="regla")


class ReglaCombinacionCondicion(Base):
    __tablename__ = "reglas_combinacion_condiciones"
    id = Column(Integer, primary_key=True)
    regla_id = Column(Integer, ForeignKey("reglas_combinacion.id"), nullable=False)
    variable_id = Column(Integer, ForeignKey("variables.id"), nullable=False)
    nivel_requerido = Column(String(20), nullable=False)

    regla = relationship("ReglaCombinacion", back_populates="condiciones")
    variable = relationship("Variable")

    __table_args__ = (UniqueConstraint("regla_id", "variable_id"),)


class Analisis(Base):
    __tablename__ = "analisis"
    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    fecha_hora = Column(TIMESTAMP, server_default=func.now())
    observaciones = Column(Text)

    valores = relationship("AnalisisValor", back_populates="analisis", cascade="all, delete-orphan")
    reglas_activadas = relationship("AnalisisReglaActivada", back_populates="analisis", cascade="all, delete-orphan")
    resultado = relationship("Resultado", back_populates="analisis", uselist=False, cascade="all, delete-orphan")
    usuario = relationship("Usuario")


class AnalisisValor(Base):
    __tablename__ = "analisis_valores"
    id = Column(Integer, primary_key=True)
    analisis_id = Column(Integer, ForeignKey("analisis.id"), nullable=False)
    variable_id = Column(Integer, ForeignKey("variables.id"), nullable=False)
    valor_ingresado = Column(Numeric(10, 3), nullable=False)
    rango_id = Column(Integer, ForeignKey("rangos_clasificacion.id"), nullable=False)
    peso = Column(Integer, nullable=False)

    analisis = relationship("Analisis", back_populates="valores")
    variable = relationship("Variable")
    rango = relationship("RangoClasificacion")

    __table_args__ = (UniqueConstraint("analisis_id", "variable_id"),)


class AnalisisReglaActivada(Base):
    __tablename__ = "analisis_reglas_activadas"
    id = Column(Integer, primary_key=True)
    analisis_id = Column(Integer, ForeignKey("analisis.id"), nullable=False)
    regla_combinacion_id = Column(Integer, ForeignKey("reglas_combinacion.id"))
    regla_individual_id = Column(Integer, ForeignKey("reglas_individuales.id"))
    peso_aplicado = Column(Integer, nullable=False)

    analisis = relationship("Analisis", back_populates="reglas_activadas")
    regla_combinacion = relationship("ReglaCombinacion")
    regla_individual = relationship("ReglaIndividual")


class Resultado(Base):
    __tablename__ = "resultados"
    id = Column(Integer, primary_key=True)
    analisis_id = Column(Integer, ForeignKey("analisis.id"), unique=True, nullable=False)
    coagulante_id = Column(Integer, ForeignKey("productos.id"))
    floculante_id = Column(Integer, ForeignKey("productos.id"))
    oxidante_id = Column(Integer, ForeignKey("productos.id"))
    requiere_ajuste_ph = Column(Boolean, nullable=False)
    regulador_ph_id = Column(Integer, ForeignKey("productos.id"))
    justificacion = Column(Text, nullable=False)
    nivel_confianza = Column(String(10), nullable=False)
    ph_dominante = Column(Boolean, nullable=False)

    analisis = relationship("Analisis", back_populates="resultado")
    coagulante = relationship("Producto", foreign_keys=[coagulante_id])
    floculante = relationship("Producto", foreign_keys=[floculante_id])
    oxidante = relationship("Producto", foreign_keys=[oxidante_id])
    regulador_ph = relationship("Producto", foreign_keys=[regulador_ph_id])

    __table_args__ = (CheckConstraint("nivel_confianza IN ('Alto','Medio','Bajo')"),)
