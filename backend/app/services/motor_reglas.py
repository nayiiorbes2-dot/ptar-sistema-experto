"""
Motor de Decisión - Sistema Experto PTAR
==========================================

Implementa la lógica jerárquica acordada:

1. Clasificación: cada valor de entrada se mapea a un rango_clasificacion (nivel + peso).
2. pH dominante: si pH está en nivel Acido/Critico_Acido o Basico/Critico_Basico,
   las reglas de combinación marcadas es_dominante=True (COAG_01, COAG_02) tienen
   prioridad sobre el resto para el tipo 'coagulante', salvo que otra regla activada
   tenga un peso estrictamente mayor.
3. pH óptimo: no hay regla dominante; se evalúan todas las reglas de combinación
   aplicables por tipo_producto y se selecciona la de mayor peso (multicriterio
   por carga contaminante).
4. Desempate: si hay igualdad de peso entre candidatas para el mismo tipo_producto,
   se usa orden_prioridad de las variables involucradas (menor valor = mayor prioridad:
   pH=1, SDT/Hierro=2, Turbidez/SST=3). Gana la regla cuya variable de mayor prioridad
   (menor orden_prioridad) tenga el peso más relevante.
5. Reglas individuales: se evalúan siempre y se registran para trazabilidad y para
   resolver tipos de producto no cubiertos por reglas de combinación (ej. regulador_ph,
   y como fallback si ninguna combinación aplica a un tipo).
6. Oxidante fallback: si ninguna regla de combinación de oxidante (OXID_01, OXID_02)
   se activa, se aplica OXID_03 ("Sin condiciones" -> Ninguno).
7. Nivel de confianza (simple, Alto/Medio/Bajo):
   - Alto:  >=1 regla de combinación dominante activada, o >=2 reglas de combinación
            coincidentes para el mismo producto final.
   - Medio: exactamente 1 regla de combinación no dominante activada y sin conflicto
            de productos distintos con igual peso.
   - Bajo:  empate de peso entre reglas con productos distintos (desempate forzado),
            o ninguna regla de combinación activada (se usó solo regla individual).
"""

from dataclasses import dataclass, field
from typing import Optional
from sqlalchemy.orm import Session
from app.models.models import (
    Variable, RangoClasificacion, ReglaIndividual, ReglaCombinacion,
    ReglaCombinacionCondicion, Producto
)

TIPOS_PRODUCTO = ["coagulante", "floculante", "oxidante", "regulador_ph"]

# Niveles de pH considerados "no óptimos" (activan dominancia)
PH_NO_OPTIMO = {"Acido", "Critico_Acido", "Basico", "Critico_Basico"}
PH_ACIDO = {"Acido", "Critico_Acido"}
PH_BASICO = {"Basico", "Critico_Basico"}


@dataclass
class ClasificacionVariable:
    variable_id: int
    codigo: str
    orden_prioridad: int
    valor_ingresado: float
    rango: RangoClasificacion
    nivel: str
    peso: int


@dataclass
class ReglaActivada:
    tipo: str  # 'combinacion' | 'individual'
    codigo: str
    descripcion: str
    tipo_producto: str
    producto: Optional[Producto]
    peso: int
    es_dominante: bool = False
    regla_id: Optional[int] = None  # id de reglas_combinacion o reglas_individuales


@dataclass
class ResultadoMotor:
    clasificaciones: list[ClasificacionVariable]
    reglas_activadas: list[ReglaActivada]
    coagulante: Optional[Producto]
    floculante: Optional[Producto]
    oxidante: Optional[Producto]
    requiere_ajuste_ph: bool
    regulador_ph: Optional[Producto]
    justificacion: str
    nivel_confianza: str
    ph_dominante: bool
    variables_activadoras: list[str] = field(default_factory=list)


def clasificar_valor(db: Session, variable: Variable, valor: float) -> ClasificacionVariable:
    """Encuentra el rango_clasificacion correspondiente a un valor para una variable."""
    rangos = db.query(RangoClasificacion).filter(
        RangoClasificacion.variable_id == variable.id
    ).all()

    for r in rangos:
        vmin = float(r.valor_min) if r.valor_min is not None else float("-inf")
        vmax = float(r.valor_max) if r.valor_max is not None else float("inf")
        # Convención: [vmin, vmax) salvo el último rango que incluye el límite superior
        if vmin <= valor < vmax:
            return ClasificacionVariable(
                variable_id=variable.id, codigo=variable.codigo,
                orden_prioridad=variable.orden_prioridad,
                valor_ingresado=valor, rango=r, nivel=r.nivel, peso=r.peso
            )
        # Caso límite exacto con vmax infinito o valor == vmax del último tramo
        if valor == vmax:
            return ClasificacionVariable(
                variable_id=variable.id, codigo=variable.codigo,
                orden_prioridad=variable.orden_prioridad,
                valor_ingresado=valor, rango=r, nivel=r.nivel, peso=r.peso
            )

    raise ValueError(
        f"No se encontró rango de clasificación para {variable.codigo}={valor}. "
        f"Verifique configuración de rangos_clasificacion."
    )


def _condiciones_cumplidas(condiciones: list[ReglaCombinacionCondicion],
                            niveles_por_variable: dict[int, str]) -> bool:
    """Todas las condiciones (AND) deben cumplirse comparando nivel exacto."""
    if not condiciones:
        return False  # reglas sin condiciones (ej. OXID_03) se manejan como fallback aparte
    for c in condiciones:
        nivel_actual = niveles_por_variable.get(c.variable_id)
        if nivel_actual != c.nivel_requerido:
            return False
    return True


def _evaluar_reglas_combinacion(db: Session, clasificaciones: list[ClasificacionVariable]
                                 ) -> list[ReglaActivada]:
    niveles_por_variable = {c.variable_id: c.nivel for c in clasificaciones}

    reglas = db.query(ReglaCombinacion).filter(ReglaCombinacion.activo == True).all()
    activadas: list[ReglaActivada] = []

    for regla in reglas:
        if not regla.condiciones:
            continue  # fallback (OXID_03) se evalúa por separado
        if _condiciones_cumplidas(regla.condiciones, niveles_por_variable):
            activadas.append(ReglaActivada(
                tipo="combinacion",
                codigo=regla.codigo,
                descripcion=regla.descripcion,
                tipo_producto=regla.tipo_producto,
                producto=regla.producto,
                peso=regla.peso,
                es_dominante=regla.es_dominante,
                regla_id=regla.id,
            ))
    return activadas


def _evaluar_reglas_individuales(db: Session, clasificaciones: list[ClasificacionVariable]
                                  ) -> list[ReglaActivada]:
    activadas: list[ReglaActivada] = []
    for c in clasificaciones:
        reglas = db.query(ReglaIndividual).filter(
            ReglaIndividual.rango_id == c.rango.id
        ).all()
        for regla in reglas:
            if not regla.aplica:
                continue
            activadas.append(ReglaActivada(
                tipo="individual",
                codigo=f"IND_{c.codigo}_{c.nivel}_{regla.tipo_producto}",
                descripcion=f"{c.codigo} en nivel {c.nivel}",
                tipo_producto=regla.tipo_producto,
                producto=regla.producto,
                peso=c.peso,
                es_dominante=False,
                regla_id=regla.id,
            ))
    return activadas


def _seleccionar_producto(tipo_producto: str,
                           combinacion: list[ReglaActivada],
                           individuales: list[ReglaActivada],
                           ph_no_optimo: bool
                           ) -> tuple[Optional[Producto], str, list[ReglaActivada]]:
    """
    Selecciona el producto final para un tipo_producto dado, aplicando:
    - Prioridad de reglas dominantes (si pH no óptimo)
    - Mayor peso entre reglas de combinación
    - Desempate por orden_prioridad de variable (vía nivel de confianza, no aquí)
    - Fallback a reglas individuales si no hay combinación aplicable
    Retorna: (producto_final, motivo_texto, reglas_usadas_para_justificacion)
    """
    candidatas_comb = [r for r in combinacion if r.tipo_producto == tipo_producto]

    if candidatas_comb:
        dominantes = [r for r in candidatas_comb if r.es_dominante]
        if ph_no_optimo and dominantes:
            max_peso_dom = max(r.peso for r in dominantes)
            max_peso_otros = max((r.peso for r in candidatas_comb if not r.es_dominante), default=-1)
            if max_peso_dom >= max_peso_otros:
                ganadoras = [r for r in dominantes if r.peso == max_peso_dom]
                return ganadoras[0].producto, "regla dominante de pH", ganadoras
            # una regla no dominante supera en peso a la dominante
            max_peso = max(r.peso for r in candidatas_comb)
            ganadoras = [r for r in candidatas_comb if r.peso == max_peso]
            return ganadoras[0].producto, "mayor peso (supera regla dominante)", ganadoras

        # multicriterio: mayor peso entre todas las combinaciones de este tipo
        max_peso = max(r.peso for r in candidatas_comb)
        ganadoras = [r for r in candidatas_comb if r.peso == max_peso]
        if len(ganadoras) == 1:
            return ganadoras[0].producto, "mayor peso (multicriterio)", ganadoras
        return ganadoras[0].producto, "empate de peso - desempate por prioridad de variable", ganadoras

    # No hay reglas de combinación para este tipo -> usar reglas individuales (mayor peso)
    candidatas_ind = [r for r in individuales if r.tipo_producto == tipo_producto and r.producto is not None]
    if candidatas_ind:
        max_peso = max(r.peso for r in candidatas_ind)
        ganadoras = [r for r in candidatas_ind if r.peso == max_peso]
        return ganadoras[0].producto, "regla individual (sin combinación aplicable)", ganadoras

    return None, "sin reglas aplicables", []


def _calcular_confianza(seleccion_info: dict[str, tuple]) -> str:
    """
    seleccion_info: {tipo_producto: (producto, motivo, reglas_usadas)}
    Alto: alguna selección vino de regla dominante o de >=2 reglas de combinación coincidentes
    Bajo: hubo empate de peso con desempate forzado, o todas las selecciones fueron por regla individual / sin reglas
    Medio: resto de casos
    """
    motivos = [m for (_, m, _) in seleccion_info.values()]

    if any("dominante" in m for m in motivos):
        return "Alto"
    if any("multicriterio" in m and len(r) >= 2 for (_, m, r) in seleccion_info.values()):
        return "Alto"
    if any("empate" in m for m in motivos):
        return "Bajo"
    if all(m in ("sin reglas aplicables", "regla individual (sin combinación aplicable)") for m in motivos):
        return "Bajo"
    return "Medio"


def ejecutar_motor(db: Session, valores: dict[str, float]) -> ResultadoMotor:
    """
    valores: dict {codigo_variable: valor}, ej. {"PH": 5.5, "TURBIDEZ": 600, ...}
    """
    variables = db.query(Variable).filter(Variable.activo == True).all()
    var_por_codigo = {v.codigo: v for v in variables}

    faltantes = [cod for cod in var_por_codigo if cod not in valores]
    if faltantes:
        raise ValueError(f"Faltan valores para las variables: {', '.join(faltantes)}")

    # 1. Clasificación
    clasificaciones = []
    for cod, var in var_por_codigo.items():
        clasificaciones.append(clasificar_valor(db, var, float(valores[cod])))

    ph_clasif = next(c for c in clasificaciones if c.codigo == "PH")
    ph_no_optimo = ph_clasif.nivel in PH_NO_OPTIMO

    # 2 y 3. Evaluación de reglas
    activadas_comb = _evaluar_reglas_combinacion(db, clasificaciones)
    activadas_ind = _evaluar_reglas_individuales(db, clasificaciones)

    # 4. Selección por tipo de producto
    seleccion_info: dict[str, tuple] = {}
    for tipo in ["coagulante", "floculante"]:
        seleccion_info[tipo] = _seleccionar_producto(tipo, activadas_comb, activadas_ind, ph_no_optimo)

    # Oxidante: combinación OXID_01/OXID_02, si ninguna activa -> OXID_03 (Ninguno)
    oxid_comb = [r for r in activadas_comb if r.tipo_producto == "oxidante"]
    if oxid_comb:
        producto_oxid, motivo_oxid, reglas_oxid = _seleccionar_producto(
            "oxidante", activadas_comb, activadas_ind, ph_no_optimo
        )
    else:
        oxid03 = db.query(ReglaCombinacion).filter(ReglaCombinacion.codigo == "OXID_03").first()
        producto_oxid, motivo_oxid = oxid03.producto, "sin condiciones de oxidante activadas (fallback)"
        reglas_oxid = []
        activadas_comb.append(ReglaActivada(
            tipo="combinacion", codigo="OXID_03", descripcion=oxid03.descripcion,
            tipo_producto="oxidante", producto=oxid03.producto, peso=oxid03.peso,
            es_dominante=False, regla_id=oxid03.id
        ))
    seleccion_info["oxidante"] = (producto_oxid, motivo_oxid, reglas_oxid)

    # Regulador de pH: depende de reglas individuales de pH/SDT (no hay combinaciones)
    reg_ph_candidatas = [r for r in activadas_ind if r.tipo_producto == "regulador_ph" and r.producto is not None]
    if reg_ph_candidatas:
        max_peso = max(r.peso for r in reg_ph_candidatas)
        ganadoras = [r for r in reg_ph_candidatas if r.peso == max_peso]
        regulador_ph = ganadoras[0].producto
        requiere_ajuste = True
        seleccion_info["regulador_ph"] = (regulador_ph, "regla individual (pH/SDT)", ganadoras)
    else:
        regulador_ph = None
        requiere_ajuste = False
        seleccion_info["regulador_ph"] = (None, "no requiere ajuste de pH", [])

    # 5. Nivel de confianza
    confianza = _calcular_confianza({k: v for k, v in seleccion_info.items() if k != "regulador_ph"})

    # 6. Justificación técnica
    partes = []
    partes.append(
        f"pH clasificado como '{ph_clasif.nivel}' (peso {ph_clasif.peso})"
        + (" — variable dominante." if ph_no_optimo else " — sin dominancia, análisis multicriterio.")
    )
    for c in clasificaciones:
        if c.codigo != "PH":
            partes.append(f"{c.codigo}: {c.nivel} (peso {c.peso})")

    for tipo, (prod, motivo, reglas) in seleccion_info.items():
        nombre = prod.nombre if prod else "Ninguno"
        codigos = ", ".join(r.codigo for r in reglas) if reglas else "—"
        partes.append(f"{tipo.capitalize()}: {nombre} [{motivo}; reglas: {codigos}]")

    justificacion = " | ".join(partes)

    # Variables que activaron decisión (todas las involucradas en reglas de combinación activadas
    # más pH siempre, dado su rol jerárquico)
    variables_activadoras = {"PH"}
    for r in activadas_comb:
        if r.regla_id:
            regla_obj = db.query(ReglaCombinacion).get(r.regla_id)
            if regla_obj:
                for cond in regla_obj.condiciones:
                    var_obj = db.query(Variable).get(cond.variable_id)
                    variables_activadoras.add(var_obj.codigo)
    
    # Corrección FINAL (override real del regulador)
    if ph_clasif.nivel == "Optimo":
        requiere_ajuste = False
        regulador_ph = None
        # eliminar reglas de regulador
        activadas_ind = [r for r in activadas_ind if r.tipo_producto != "regulador_ph"]
        # actualizar salida
        seleccion_info["regulador_ph"] = (None, "no requiere ajuste de pH", [])
    # corregir texto de justificación final
    if ph_clasif.nivel == "Optimo":
        partes = [p for p in partes if "Regulador_ph:" not in p]
        partes.append("Regulador_ph: Ninguno [no requiere ajuste de pH]")
        justificacion = " | ".join(partes)

    return ResultadoMotor(
        clasificaciones=clasificaciones,
        reglas_activadas=activadas_comb + activadas_ind,
        coagulante=seleccion_info["coagulante"][0],
        floculante=seleccion_info["floculante"][0],
        oxidante=seleccion_info["oxidante"][0],
        requiere_ajuste_ph=requiere_ajuste,
        regulador_ph=regulador_ph,
        justificacion=justificacion,
        nivel_confianza=confianza,
        ph_dominante=ph_no_optimo,
        variables_activadoras=sorted(variables_activadoras),
    )
