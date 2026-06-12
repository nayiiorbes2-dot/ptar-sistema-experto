from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import get_db
from app.core.security import get_current_user, require_roles
from app.models.models import (
    Analisis, AnalisisValor, AnalisisReglaActivada, Resultado, Usuario, Variable
)
from app.schemas.schemas import (
    AnalisisInput, AnalisisOut, AnalisisResumenOut, ClasificacionOut,
    ReglaActivadaOut, ResultadoOut
)
from app.services.motor_reglas import ejecutar_motor

router = APIRouter(prefix="/analisis", tags=["Análisis"])


@router.post("", response_model=AnalisisOut, status_code=201)
def crear_analisis(
    data: AnalisisInput,
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_roles("admin", "operador")),
):
    valores = {
        "PH": data.PH, "TURBIDEZ": data.TURBIDEZ, "SST": data.SST,
        "SDT": data.SDT, "HIERRO": data.HIERRO,
    }

    try:
        resultado_motor = ejecutar_motor(db, valores)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Persistir análisis
    analisis = Analisis(usuario_id=1, observaciones=data.observaciones)
    db.add(analisis)
    db.flush()  # obtener id

    for c in resultado_motor.clasificaciones:
        db.add(AnalisisValor(
            analisis_id=analisis.id,
            variable_id=c.variable_id,
            valor_ingresado=c.valor_ingresado,
            rango_id=c.rango.id,
            peso=c.peso,
        ))

    for r in resultado_motor.reglas_activadas:
        db.add(AnalisisReglaActivada(
            analisis_id=analisis.id,
            regla_combinacion_id=r.regla_id if r.tipo == "combinacion" else None,
            regla_individual_id=r.regla_id if r.tipo == "individual" else None,
            peso_aplicado=r.peso,
        ))

    resultado_db = Resultado(
        analisis_id=analisis.id,
        coagulante_id=resultado_motor.coagulante.id if resultado_motor.coagulante else None,
        floculante_id=resultado_motor.floculante.id if resultado_motor.floculante else None,
        oxidante_id=resultado_motor.oxidante.id if resultado_motor.oxidante else None,
        requiere_ajuste_ph=resultado_motor.requiere_ajuste_ph,
        regulador_ph_id=resultado_motor.regulador_ph.id if resultado_motor.regulador_ph else None,
        justificacion=resultado_motor.justificacion,
        nivel_confianza=resultado_motor.nivel_confianza,
        ph_dominante=resultado_motor.ph_dominante,
    )
    db.add(resultado_db)
    db.commit()
    db.refresh(analisis)

    return _to_analisis_out(analisis, resultado_motor, "admin")


def _to_analisis_out(analisis: Analisis, resultado_motor, usuario_nombre: str) -> AnalisisOut:
    clasificaciones = [
        ClasificacionOut(
            variable=c.codigo, valor=c.valor_ingresado, nivel=c.nivel,
            peso=c.peso, etiqueta_escala=c.rango.etiqueta_escala
        )
        for c in resultado_motor.clasificaciones
    ]
    reglas = [
        ReglaActivadaOut(
            tipo=r.tipo, codigo=r.codigo, descripcion=r.descripcion,
            tipo_producto=r.tipo_producto,
            producto=r.producto.nombre if r.producto else None,
            peso=r.peso, es_dominante=r.es_dominante
        )
        for r in resultado_motor.reglas_activadas
    ]
    resultado = ResultadoOut(
        coagulante=resultado_motor.coagulante.nombre if resultado_motor.coagulante else "Ninguno",
        floculante=resultado_motor.floculante.nombre if resultado_motor.floculante else "Ninguno",
        oxidante=resultado_motor.oxidante.nombre if resultado_motor.oxidante else "No aplicar oxidante",
        requiere_ajuste_ph=resultado_motor.requiere_ajuste_ph,
        regulador_ph=resultado_motor.regulador_ph.nombre if resultado_motor.regulador_ph else "No requiere ajuste",
        justificacion=resultado_motor.justificacion,
        nivel_confianza=resultado_motor.nivel_confianza,
        ph_dominante=resultado_motor.ph_dominante,
        variables_activadoras=resultado_motor.variables_activadoras,
    )
    return AnalisisOut(
        id=analisis.id, fecha_hora=analisis.fecha_hora, usuario=usuario_nombre,
        clasificaciones=clasificaciones, reglas_activadas=reglas, resultado=resultado
    )


@router.get("", response_model=list[AnalisisResumenOut])
def listar_analisis(
    db: Session = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
    skip: int = 0, limit: int = 50,
):
    analisis_list = (
        db.query(Analisis)
        .order_by(Analisis.fecha_hora.desc())
        .offset(skip).limit(limit).all()
    )
    out = []
    for a in analisis_list:
        r = a.resultado
        out.append(AnalisisResumenOut(
            id=a.id, fecha_hora=a.fecha_hora, usuario=a.usuario.nombre,
            coagulante=r.coagulante.nombre if r and r.coagulante else None,
            floculante=r.floculante.nombre if r and r.floculante else None,
            oxidante=r.oxidante.nombre if r and r.oxidante else None,
            nivel_confianza=r.nivel_confianza if r else "—",
        ))
    return out


@router.get("/{analisis_id}", response_model=AnalisisOut)
def obtener_analisis(
    analisis_id: int,
    db: Session = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
):
    analisis = db.query(Analisis).filter(Analisis.id == analisis_id).first()
    if not analisis:
        raise HTTPException(status_code=404, detail="Análisis no encontrado")

    r = analisis.resultado
    clasificaciones = [
        ClasificacionOut(
            variable=v.variable.codigo, valor=float(v.valor_ingresado),
            nivel=v.rango.nivel, peso=v.peso, etiqueta_escala=v.rango.etiqueta_escala
        )
        for v in analisis.valores
    ]
    reglas = []
    for ra in analisis.reglas_activadas:
        if ra.regla_combinacion_id:
            rc = ra.regla_combinacion
            reglas.append(ReglaActivadaOut(
                tipo="combinacion", codigo=rc.codigo, descripcion=rc.descripcion,
                tipo_producto=rc.tipo_producto,
                producto=rc.producto.nombre if rc.producto else None,
                peso=ra.peso_aplicado, es_dominante=rc.es_dominante
            ))
        else:
            ri = ra.regla_individual
            reglas.append(ReglaActivadaOut(
                tipo="individual", codigo=f"IND_{ri.id}",
                descripcion="Regla individual por rango",
                tipo_producto=ri.tipo_producto,
                producto=ri.producto.nombre if ri.producto else None,
                peso=ra.peso_aplicado, es_dominante=False
            ))

    resultado_out = ResultadoOut(
        coagulante=r.coagulante.nombre if r.coagulante else "Ninguno",
        floculante=r.floculante.nombre if r.floculante else "Ninguno",
        oxidante=r.oxidante.nombre if r.oxidante else "No aplicar oxidante",
        requiere_ajuste_ph=r.requiere_ajuste_ph,
        regulador_ph=r.regulador_ph.nombre if r.regulador_ph else "No requiere ajuste",
        justificacion=r.justificacion,
        nivel_confianza=r.nivel_confianza,
        ph_dominante=r.ph_dominante,
        variables_activadoras=[c.variable for c in clasificaciones],
    )

    return AnalisisOut(
        id=analisis.id, fecha_hora=analisis.fecha_hora, usuario=analisis.usuario.nombre,
        clasificaciones=clasificaciones, reglas_activadas=reglas, resultado=resultado_out
    )
