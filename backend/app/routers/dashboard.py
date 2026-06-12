from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.config import get_db
from app.core.security import get_current_user
from app.models.models import Analisis, AnalisisValor, Resultado, Variable, Producto, Usuario
from app.schemas.schemas import DashboardOut

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), _user: Usuario = Depends(get_current_user)):
    total = db.query(func.count(Analisis.id)).scalar()

    tratamientos: dict[str, dict[str, int]] = {
        "coagulante": {}, "floculante": {}, "oxidante": {}, "regulador_ph": {}
    }
    for tipo in tratamientos:
        col = getattr(Resultado, f"{tipo}_id")
        rows = (
            db.query(Producto.nombre, func.count(Resultado.id))
            .join(Producto, col == Producto.id)
            .group_by(Producto.nombre)
            .all()
        )
        tratamientos[tipo] = {nombre: cnt for nombre, cnt in rows}

    variables_rows = (
        db.query(Variable.codigo, func.avg(AnalisisValor.valor_ingresado))
        .join(AnalisisValor, AnalisisValor.variable_id == Variable.id)
        .group_by(Variable.codigo)
        .all()
    )
    variables_promedio = {codigo: float(avg) for codigo, avg in variables_rows}

    confianza_rows = (
        db.query(Resultado.nivel_confianza, func.count(Resultado.id))
        .group_by(Resultado.nivel_confianza)
        .all()
    )
    confianza_dist = {nivel: cnt for nivel, cnt in confianza_rows}
    for nivel in ("Alto", "Medio", "Bajo"):
        confianza_dist.setdefault(nivel, 0)

    return DashboardOut(
        total_analisis=total or 0,
        tratamientos_mas_recomendados=tratamientos,
        variables_promedio=variables_promedio,
        confianza_distribucion=confianza_dist,
    )
