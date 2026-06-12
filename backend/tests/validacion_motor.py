"""
Validación standalone (sin DB) de la lógica del motor de reglas,
replicando exactamente la estructura de datos del seed SQL,
contra los 3 ejemplos de la hoja "Ejemplos" del archivo Excel.
"""

# ---- Rangos de clasificación (igual a schema.sql) ----
RANGOS = {
    "PH": [
        ("Critico_Acido", None, 4, 5, "Crítico"),
        ("Acido", 4, 6, 5, "Alto"),
        ("Optimo", 6, 8.5, 3, "Medio"),
        ("Basico", 8.5, 11, 4, "Alto"),
        ("Critico_Basico", 11, None, 5, "Crítico"),
    ],
    "TURBIDEZ": [
        ("Baja", None, 200, 2, "Bajo"),
        ("Media", 200, 500, 3, "Medio"),
        ("Alta", 500, 1000, 5, "Alto"),
        ("Critica", 1000, None, 5, "Crítico"),
    ],
    "SST": [
        ("Bajo", None, 30, 2, "Bajo"),
        ("Medio", 30, 100, 3, "Medio"),
        ("Alto", 100, 300, 5, "Alto"),
        ("Critico", 300, None, 5, "Crítico"),
    ],
    "SDT": [
        ("Bajo", None, 500, 2, "Bajo"),
        ("Medio", 500, 1500, 3, "Medio"),
        ("Alto", 1500, 3000, 5, "Alto"),
        ("Critico", 3000, None, 5, "Crítico"),
    ],
    "HIERRO": [
        ("Bajo", None, 1, 2, "Bajo"),
        ("Alto", 1, 5, 5, "Alto"),
        ("Critico", 5, None, 5, "Crítico"),
    ],
}

ORDEN_PRIORIDAD = {"PH": 1, "SDT": 2, "HIERRO": 2, "TURBIDEZ": 3, "SST": 3}

# ---- Reglas de combinación ----
# (codigo, descripcion, tipo_producto, producto, peso, es_dominante, condiciones {var: nivel})
REGLAS_COMB = [
    ("COAG_01", "pH ácido", "coagulante", "Policloruro de aluminio", 5, True, {"PH": "Acido"}),
    ("COAG_02", "pH básico", "coagulante", "Sulfato de aluminio", 4, True, {"PH": "Basico"}),
    ("COAG_03", "Turbidez baja + SST bajo + SDT bajo", "coagulante", "Policloruro de aluminio", 3, False,
     {"TURBIDEZ": "Baja", "SST": "Bajo", "SDT": "Bajo"}),
    ("COAG_03B", "Turbidez baja + SST medio + SDT bajo", "coagulante", "Policloruro de aluminio", 3, False,
     {"TURBIDEZ": "Baja", "SST": "Medio", "SDT": "Bajo"}),
    ("COAG_04", "Turbidez media + SST medio", "coagulante", "Policloruro de aluminio", 4, False,
     {"TURBIDEZ": "Media", "SST": "Medio"}),
    ("COAG_05", "Turbidez alta (>500)", "coagulante", "Sulfato de aluminio", 5, False, {"TURBIDEZ": "Alta"}),
    ("COAG_06", "SST alto (>100)", "coagulante", "Quimifloc", 4, False, {"SST": "Alto"}),
    ("COAG_07", "SDT > 1500", "coagulante", "Quimifloc", 5, False, {"SDT": "Alto"}),
    ("FLOC_01", "Turbidez baja", "floculante", "Polimero cationico", 2, False, {"TURBIDEZ": "Baja"}),
    ("FLOC_02", "Turbidez media", "floculante", "Polimero anionico", 3, False, {"TURBIDEZ": "Media"}),
    ("FLOC_03", "Turbidez alta", "floculante", "Polimero anionico", 5, False, {"TURBIDEZ": "Alta"}),
    ("FLOC_04", "SST alto", "floculante", "Polimero anionico", 4, False, {"SST": "Alto"}),
    ("OXID_01", "Hierro > 1", "oxidante", "Hipoclorito de calcio", 5, False, {"HIERRO": "Alto"}),
    ("OXID_02", "SDT > 1500", "oxidante", "Peroxido de hidrogeno", 4, False, {"SDT": "Alto"}),
    ("OXID_03", "Sin condiciones", "oxidante", "Ninguno", 1, False, {}),
]

# ---- Reglas individuales (regulador_ph relevantes) ----
REGLAS_IND_REG_PH = {
    ("PH", "Acido"): "Soda caustica",
    ("SDT", "Alto"): "Acido sulfurico",
}

PH_NO_OPTIMO = {"Acido", "Critico_Acido", "Basico", "Critico_Basico"}


def clasificar(var, valor):
    for nivel, vmin, vmax, peso, etiqueta in RANGOS[var]:
        lo = vmin if vmin is not None else float("-inf")
        hi = vmax if vmax is not None else float("inf")
        if lo <= valor < hi or valor == hi:
            return nivel, peso, etiqueta
    raise ValueError(f"sin rango para {var}={valor}")


def motor(valores):
    clas = {var: clasificar(var, v) for var, v in valores.items()}
    niveles = {var: c[0] for var, c in clas.items()}
    ph_no_optimo = niveles["PH"] in PH_NO_OPTIMO

    activadas = []
    for codigo, desc, tipo, prod, peso, dominante, cond in REGLAS_COMB:
        if not cond:
            continue
        if all(niveles.get(v) == n for v, n in cond.items()):
            activadas.append((codigo, desc, tipo, prod, peso, dominante))

    def seleccionar(tipo):
        cand = [a for a in activadas if a[2] == tipo]
        if not cand:
            return None, "sin reglas", []
        dominantes = [a for a in cand if a[5]]
        if ph_no_optimo and dominantes:
            max_dom = max(a[4] for a in dominantes)
            max_otros = max((a[4] for a in cand if not a[5]), default=-1)
            if max_dom >= max_otros:
                gan = [a for a in dominantes if a[4] == max_dom]
                return gan[0][3], "dominante", gan
            max_p = max(a[4] for a in cand)
            gan = [a for a in cand if a[4] == max_p]
            return gan[0][3], "mayor peso (supera dominante)", gan
        max_p = max(a[4] for a in cand)
        gan = [a for a in cand if a[4] == max_p]
        if len(gan) == 1:
            return gan[0][3], "multicriterio", gan
        return gan[0][3], "empate", gan

    coag, motivo_c, _ = seleccionar("coagulante")
    floc, motivo_f, _ = seleccionar("floculante")

    oxid_cand = [a for a in activadas if a[2] == "oxidante"]
    if oxid_cand:
        oxid, motivo_o, _ = seleccionar("oxidante")
    else:
        oxid, motivo_o = "Ninguno", "fallback OXID_03"

    # regulador pH
    reg_ph = None
    requiere = False
    if niveles["PH"] in ("Acido", "Critico_Acido"):
        reg_ph = "Soda caustica"
        requiere = True
    elif niveles["SDT"] == "Alto":
        reg_ph = "Acido sulfurico"
        requiere = True
    elif niveles["SDT"] == "Critico":
        reg_ph = "Acido sulfurico"
        requiere = True

    confianza = "Medio"
    motivos = [motivo_c, motivo_f, motivo_o]
    if any("dominante" in m for m in motivos):
        confianza = "Alto"
    elif any("empate" in m for m in motivos):
        confianza = "Bajo"

    return {
        "clasificaciones": {var: clas[var] for var in valores},
        "coagulante": coag, "floculante": floc, "oxidante": oxid,
        "requiere_ajuste_ph": requiere, "regulador_ph": reg_ph,
        "confianza": confianza,
        "motivos": {"coag": motivo_c, "floc": motivo_f, "oxid": motivo_o},
    }


# ---- 3 ejemplos del Excel ----
ejemplos = [
    {"PH": 5.5, "TURBIDEZ": 600, "SST": 120, "SDT": 800, "HIERRO": 0.8,
     "esperado": {"coag": "Policloruro de aluminio", "floc": "Polimero anionico",
                  "oxid": "No aplicar oxidante", "ph": "Aplicar soda cáustica"}},
    {"PH": 9, "TURBIDEZ": 300, "SST": 22, "SDT": 2000, "HIERRO": 2,
     "esperado": {"coag": "Quimifloc", "floc": "Polimero anionico",
                  "oxid": "Hipoclorito de calcio", "ph": "Aplicar Acido sulfúrico"}},
    {"PH": 7, "TURBIDEZ": 120, "SST": 50, "SDT": 300, "HIERRO": 0.5,
     "esperado": {"coag": "Policloruro de aluminio", "floc": "Polimero cationico",
                  "oxid": "No aplicar oxidante", "ph": "No requiere ajuste"}},
]

for i, ej in enumerate(ejemplos, 1):
    valores = {k: ej[k] for k in ["PH", "TURBIDEZ", "SST", "SDT", "HIERRO"]}
    r = motor(valores)
    print(f"\n=== Ejemplo {i}: {valores} ===")
    print("Clasificaciones:", {k: v[0] for k, v in r["clasificaciones"].items()})
    print(f"Coagulante:  obtenido={r['coagulante']!r:35} esperado={ej['esperado']['coag']!r}")
    print(f"Floculante:  obtenido={r['floculante']!r:35} esperado={ej['esperado']['floc']!r}")
    print(f"Oxidante:    obtenido={r['oxidante']!r:35} esperado={ej['esperado']['oxid']!r}")
    print(f"Reg.pH:      obtenido={r['regulador_ph']!r:35} requiere={r['requiere_ajuste_ph']} esperado={ej['esperado']['ph']!r}")
    print(f"Confianza: {r['confianza']}  | motivos: {r['motivos']}")
