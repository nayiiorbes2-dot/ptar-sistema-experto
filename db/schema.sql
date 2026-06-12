-- =========================================================
-- Sistema Experto PTAR - Esquema PostgreSQL
-- =========================================================

CREATE TABLE usuarios (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    rol VARCHAR(20) NOT NULL CHECK (rol IN ('admin','operador','consultor')),
    activo BOOLEAN DEFAULT TRUE,
    creado_en TIMESTAMP DEFAULT now()
);

CREATE TABLE variables (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(30) UNIQUE NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    unidad VARCHAR(20),
    orden_prioridad INT NOT NULL,
    activo BOOLEAN DEFAULT TRUE
);

CREATE TABLE rangos_clasificacion (
    id SERIAL PRIMARY KEY,
    variable_id INT NOT NULL REFERENCES variables(id) ON DELETE CASCADE,
    nivel VARCHAR(20) NOT NULL,
    valor_min NUMERIC(10,3),
    valor_max NUMERIC(10,3),
    peso INT NOT NULL CHECK (peso BETWEEN 1 AND 5),
    etiqueta_escala VARCHAR(20),
    UNIQUE(variable_id, nivel)
);
CREATE INDEX idx_rangos_variable ON rangos_clasificacion(variable_id, valor_min, valor_max);

CREATE TABLE productos (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) UNIQUE NOT NULL,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('coagulante','floculante','oxidante','regulador_ph')),
    descripcion TEXT
);

CREATE TABLE reglas_individuales (
    id SERIAL PRIMARY KEY,
    rango_id INT NOT NULL REFERENCES rangos_clasificacion(id) ON DELETE CASCADE,
    producto_id INT REFERENCES productos(id),
    tipo_producto VARCHAR(20) NOT NULL CHECK (tipo_producto IN ('coagulante','floculante','oxidante','regulador_ph')),
    es_opcional BOOLEAN DEFAULT FALSE,
    aplica BOOLEAN DEFAULT TRUE
);
CREATE INDEX idx_reglas_ind_rango ON reglas_individuales(rango_id);

CREATE TABLE reglas_combinacion (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(50) UNIQUE NOT NULL,
    descripcion TEXT NOT NULL,
    tipo_producto VARCHAR(20) NOT NULL CHECK (tipo_producto IN ('coagulante','floculante','oxidante','regulador_ph')),
    producto_id INT REFERENCES productos(id),
    peso INT NOT NULL,
    es_dominante BOOLEAN DEFAULT FALSE,
    activo BOOLEAN DEFAULT TRUE
);

CREATE TABLE reglas_combinacion_condiciones (
    id SERIAL PRIMARY KEY,
    regla_id INT NOT NULL REFERENCES reglas_combinacion(id) ON DELETE CASCADE,
    variable_id INT NOT NULL REFERENCES variables(id),
    nivel_requerido VARCHAR(20) NOT NULL,
    UNIQUE(regla_id, variable_id)
);
CREATE INDEX idx_reglas_cond_regla ON reglas_combinacion_condiciones(regla_id);

CREATE TABLE analisis (
    id SERIAL PRIMARY KEY,
    usuario_id INT NOT NULL REFERENCES usuarios(id),
    fecha_hora TIMESTAMP DEFAULT now(),
    observaciones TEXT
);
CREATE INDEX idx_analisis_fecha ON analisis(fecha_hora);
CREATE INDEX idx_analisis_usuario ON analisis(usuario_id);

CREATE TABLE analisis_valores (
    id SERIAL PRIMARY KEY,
    analisis_id INT NOT NULL REFERENCES analisis(id) ON DELETE CASCADE,
    variable_id INT NOT NULL REFERENCES variables(id),
    valor_ingresado NUMERIC(10,3) NOT NULL,
    rango_id INT NOT NULL REFERENCES rangos_clasificacion(id),
    peso INT NOT NULL,
    UNIQUE(analisis_id, variable_id)
);
CREATE INDEX idx_analisis_valores_analisis ON analisis_valores(analisis_id);

CREATE TABLE analisis_reglas_activadas (
    id SERIAL PRIMARY KEY,
    analisis_id INT NOT NULL REFERENCES analisis(id) ON DELETE CASCADE,
    regla_combinacion_id INT REFERENCES reglas_combinacion(id),
    regla_individual_id INT REFERENCES reglas_individuales(id),
    peso_aplicado INT NOT NULL,
    CHECK (
        (regla_combinacion_id IS NOT NULL AND regla_individual_id IS NULL)
        OR (regla_combinacion_id IS NULL AND regla_individual_id IS NOT NULL)
    )
);
CREATE INDEX idx_reglas_activadas_analisis ON analisis_reglas_activadas(analisis_id);

CREATE TABLE resultados (
    id SERIAL PRIMARY KEY,
    analisis_id INT UNIQUE NOT NULL REFERENCES analisis(id) ON DELETE CASCADE,
    coagulante_id INT REFERENCES productos(id),
    floculante_id INT REFERENCES productos(id),
    oxidante_id INT REFERENCES productos(id),
    requiere_ajuste_ph BOOLEAN NOT NULL,
    regulador_ph_id INT REFERENCES productos(id),
    justificacion TEXT NOT NULL,
    nivel_confianza VARCHAR(10) NOT NULL CHECK (nivel_confianza IN ('Alto','Medio','Bajo')),
    ph_dominante BOOLEAN NOT NULL
);

-- =========================================================
-- SEED DATA
-- =========================================================

-- Variables (orden_prioridad: pH=1 dominante, SDT/Hierro=2 riesgo quimico, Turbidez/SST=3 carga fisica)
INSERT INTO variables (codigo, nombre, unidad, orden_prioridad) VALUES
('PH','pH','escala',1),
('TURBIDEZ','Turbidez','NTU',3),
('SST','Sólidos Suspendidos Totales','mg/L',3),
('SDT','Sólidos Disueltos Totales','mg/L',2),
('HIERRO','Hierro','mg/L',2);

-- Productos
INSERT INTO productos (nombre, tipo) VALUES
('Policloruro de aluminio','coagulante'),
('Sulfato de aluminio','coagulante'),
('Quimifloc','coagulante'),
('Polimero anionico','floculante'),
('Polimero cationico','floculante'),
('Hipoclorito de calcio','oxidante'),
('Peroxido de hidrogeno','oxidante'),
('Soda caustica','regulador_ph'),
('Acido sulfurico','regulador_ph');

-- Rangos de clasificación (incluye nivel Critico propuesto)
-- pH
INSERT INTO rangos_clasificacion (variable_id, nivel, valor_min, valor_max, peso, etiqueta_escala) VALUES
((SELECT id FROM variables WHERE codigo='PH'), 'Critico_Acido', NULL, 4, 5, 'Crítico'),
((SELECT id FROM variables WHERE codigo='PH'), 'Acido', 4, 6, 5, 'Alto'),
((SELECT id FROM variables WHERE codigo='PH'), 'Optimo', 6, 8.5, 3, 'Medio'),
((SELECT id FROM variables WHERE codigo='PH'), 'Basico', 8.5, 11, 4, 'Alto'),
((SELECT id FROM variables WHERE codigo='PH'), 'Critico_Basico', 11, NULL, 5, 'Crítico');

-- Turbidez
INSERT INTO rangos_clasificacion (variable_id, nivel, valor_min, valor_max, peso, etiqueta_escala) VALUES
((SELECT id FROM variables WHERE codigo='TURBIDEZ'), 'Baja', NULL, 200, 2, 'Bajo'),
((SELECT id FROM variables WHERE codigo='TURBIDEZ'), 'Media', 200, 500, 3, 'Medio'),
((SELECT id FROM variables WHERE codigo='TURBIDEZ'), 'Alta', 500, 1000, 5, 'Alto'),
((SELECT id FROM variables WHERE codigo='TURBIDEZ'), 'Critica', 1000, NULL, 5, 'Crítico');

-- SST
INSERT INTO rangos_clasificacion (variable_id, nivel, valor_min, valor_max, peso, etiqueta_escala) VALUES
((SELECT id FROM variables WHERE codigo='SST'), 'Bajo', NULL, 30, 2, 'Bajo'),
((SELECT id FROM variables WHERE codigo='SST'), 'Medio', 30, 100, 3, 'Medio'),
((SELECT id FROM variables WHERE codigo='SST'), 'Alto', 100, 300, 5, 'Alto'),
((SELECT id FROM variables WHERE codigo='SST'), 'Critico', 300, NULL, 5, 'Crítico');

-- SDT
INSERT INTO rangos_clasificacion (variable_id, nivel, valor_min, valor_max, peso, etiqueta_escala) VALUES
((SELECT id FROM variables WHERE codigo='SDT'), 'Bajo', NULL, 500, 2, 'Bajo'),
((SELECT id FROM variables WHERE codigo='SDT'), 'Medio', 500, 1500, 3, 'Medio'),
((SELECT id FROM variables WHERE codigo='SDT'), 'Alto', 1500, 3000, 5, 'Alto'),
((SELECT id FROM variables WHERE codigo='SDT'), 'Critico', 3000, NULL, 5, 'Crítico');

-- Hierro
INSERT INTO rangos_clasificacion (variable_id, nivel, valor_min, valor_max, peso, etiqueta_escala) VALUES
((SELECT id FROM variables WHERE codigo='HIERRO'), 'Bajo', NULL, 1, 2, 'Bajo'),
((SELECT id FROM variables WHERE codigo='HIERRO'), 'Alto', 1, 5, 5, 'Alto'),
((SELECT id FROM variables WHERE codigo='HIERRO'), 'Critico', 5, NULL, 5, 'Crítico');

-- Reglas individuales (hoja "Información")
-- pH < 6 (Acido)
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Acido'),
 (SELECT id FROM productos WHERE nombre='Polimero cationico'),'floculante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Acido'),
 (SELECT id FROM productos WHERE nombre='Peroxido de hidrogeno'),'oxidante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Acido'),
 (SELECT id FROM productos WHERE nombre='Soda caustica'),'regulador_ph',FALSE,TRUE);

-- pH Optimo
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Optimo'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Optimo'),
 NULL,'oxidante',TRUE,FALSE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Optimo'),
 NULL,'regulador_ph',FALSE,FALSE);

-- pH Basico
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Basico'),
 (SELECT id FROM productos WHERE nombre='Sulfato de aluminio'),'coagulante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Basico'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Basico'),
 NULL,'oxidante',TRUE,FALSE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='PH') AND nivel='Basico'),
 NULL,'regulador_ph',FALSE,FALSE);

-- Turbidez Baja
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='TURBIDEZ') AND nivel='Baja'),
 (SELECT id FROM productos WHERE nombre='Quimifloc'),'coagulante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='TURBIDEZ') AND nivel='Baja'),
 (SELECT id FROM productos WHERE nombre='Polimero cationico'),'floculante',FALSE,TRUE);

-- Turbidez Media
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='TURBIDEZ') AND nivel='Media'),
 (SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),'coagulante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='TURBIDEZ') AND nivel='Media'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',TRUE,TRUE);

-- Turbidez Alta
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='TURBIDEZ') AND nivel='Alta'),
 (SELECT id FROM productos WHERE nombre='Sulfato de aluminio'),'coagulante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='TURBIDEZ') AND nivel='Alta'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',FALSE,TRUE);

-- SST Bajo
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SST') AND nivel='Bajo'),
 (SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),'coagulante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SST') AND nivel='Bajo'),
 (SELECT id FROM productos WHERE nombre='Polimero cationico'),'floculante',FALSE,TRUE);

-- SST Medio
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SST') AND nivel='Medio'),
 (SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),'coagulante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SST') AND nivel='Medio'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',TRUE,TRUE);

-- SST Alto
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SST') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Quimifloc'),'coagulante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SST') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',FALSE,TRUE);

-- SDT Bajo
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Bajo'),
 (SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),'coagulante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Bajo'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Bajo'),
 NULL,'oxidante',FALSE,FALSE);

-- SDT Medio
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Medio'),
 (SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),'coagulante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Medio'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Medio'),
 NULL,'oxidante',FALSE,FALSE);

-- SDT Alto
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Quimifloc'),'coagulante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Polimero cationico'),'floculante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Peroxido de hidrogeno'),'oxidante',FALSE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='SDT') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Acido sulfurico'),'regulador_ph',FALSE,TRUE);

-- Hierro Bajo
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='HIERRO') AND nivel='Bajo'),
 (SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),'coagulante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='HIERRO') AND nivel='Bajo'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='HIERRO') AND nivel='Bajo'),
 NULL,'oxidante',FALSE,FALSE);

-- Hierro Alto
INSERT INTO reglas_individuales (rango_id, producto_id, tipo_producto, es_opcional, aplica) VALUES
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='HIERRO') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Sulfato de aluminio'),'coagulante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='HIERRO') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Polimero anionico'),'floculante',TRUE,TRUE),
((SELECT id FROM rangos_clasificacion WHERE variable_id=(SELECT id FROM variables WHERE codigo='HIERRO') AND nivel='Alto'),
 (SELECT id FROM productos WHERE nombre='Hipoclorito de calcio'),'oxidante',FALSE,TRUE);

-- Reglas de combinación (hoja "Clasificaciones")
INSERT INTO reglas_combinacion (codigo, descripcion, tipo_producto, producto_id, peso, es_dominante) VALUES
('COAG_01','pH ácido','coagulante',(SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),5,TRUE),
('COAG_02','pH básico','coagulante',(SELECT id FROM productos WHERE nombre='Sulfato de aluminio'),4,TRUE),
('COAG_03','Turbidez baja + SST bajo + SDT bajo','coagulante',(SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),3,FALSE),
('COAG_04','Turbidez media + SST medio','coagulante',(SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),4,FALSE),
('COAG_05','Turbidez alta (>500)','coagulante',(SELECT id FROM productos WHERE nombre='Sulfato de aluminio'),5,FALSE),
('COAG_06','SST alto (>100)','coagulante',(SELECT id FROM productos WHERE nombre='Quimifloc'),4,FALSE),
('COAG_07','SDT > 1500','coagulante',(SELECT id FROM productos WHERE nombre='Quimifloc'),5,FALSE),
('COAG_03B','Turbidez baja + SST medio + SDT bajo','coagulante',(SELECT id FROM productos WHERE nombre='Policloruro de aluminio'),3,FALSE),
('FLOC_01','Turbidez baja','floculante',(SELECT id FROM productos WHERE nombre='Polimero cationico'),2,FALSE),
('FLOC_02','Turbidez media','floculante',(SELECT id FROM productos WHERE nombre='Polimero anionico'),3,FALSE),
('FLOC_03','Turbidez alta','floculante',(SELECT id FROM productos WHERE nombre='Polimero anionico'),5,FALSE),
('FLOC_04','SST alto','floculante',(SELECT id FROM productos WHERE nombre='Polimero anionico'),4,FALSE),
('OXID_01','Hierro > 1','oxidante',(SELECT id FROM productos WHERE nombre='Hipoclorito de calcio'),5,FALSE),
('OXID_02','SDT > 1500','oxidante',(SELECT id FROM productos WHERE nombre='Peroxido de hidrogeno'),4,FALSE),
('OXID_03','Sin condiciones','oxidante',NULL,1,FALSE);

-- Condiciones de las reglas de combinación
-- COAG_01: pH = Acido (incluye Critico_Acido)
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_01'),(SELECT id FROM variables WHERE codigo='PH'),'Acido');

-- COAG_02: pH = Basico
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_02'),(SELECT id FROM variables WHERE codigo='PH'),'Basico');

-- COAG_03: Turbidez Baja + SST Bajo + SDT Bajo
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_03'),(SELECT id FROM variables WHERE codigo='TURBIDEZ'),'Baja'),
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_03'),(SELECT id FROM variables WHERE codigo='SST'),'Bajo'),
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_03'),(SELECT id FROM variables WHERE codigo='SDT'),'Bajo');

-- COAG_03B: Turbidez Baja + SST Medio + SDT Bajo
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_03B'),(SELECT id FROM variables WHERE codigo='TURBIDEZ'),'Baja'),
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_03B'),(SELECT id FROM variables WHERE codigo='SST'),'Medio'),
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_03B'),(SELECT id FROM variables WHERE codigo='SDT'),'Bajo');

-- COAG_04: Turbidez Media + SST Medio
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_04'),(SELECT id FROM variables WHERE codigo='TURBIDEZ'),'Media'),
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_04'),(SELECT id FROM variables WHERE codigo='SST'),'Medio');

-- COAG_05: Turbidez Alta
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_05'),(SELECT id FROM variables WHERE codigo='TURBIDEZ'),'Alta');

-- COAG_06: SST Alto
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_06'),(SELECT id FROM variables WHERE codigo='SST'),'Alto');

-- COAG_07: SDT Alto (>1500)
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='COAG_07'),(SELECT id FROM variables WHERE codigo='SDT'),'Alto');

-- FLOC_01: Turbidez Baja
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='FLOC_01'),(SELECT id FROM variables WHERE codigo='TURBIDEZ'),'Baja');

-- FLOC_02: Turbidez Media
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='FLOC_02'),(SELECT id FROM variables WHERE codigo='TURBIDEZ'),'Media');

-- FLOC_03: Turbidez Alta
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='FLOC_03'),(SELECT id FROM variables WHERE codigo='TURBIDEZ'),'Alta');

-- FLOC_04: SST Alto
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='FLOC_04'),(SELECT id FROM variables WHERE codigo='SST'),'Alto');

-- OXID_01: Hierro Alto
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='OXID_01'),(SELECT id FROM variables WHERE codigo='HIERRO'),'Alto');

-- OXID_02: SDT Alto (>1500)
INSERT INTO reglas_combinacion_condiciones (regla_id, variable_id, nivel_requerido) VALUES
((SELECT id FROM reglas_combinacion WHERE codigo='OXID_02'),(SELECT id FROM variables WHERE codigo='SDT'),'Alto');

-- OXID_03 (Sin condiciones / fallback) -> no tiene fila en condiciones, se evalúa si nada más aplicó

-- Usuario admin inicial (password: admin123 - CAMBIAR EN PRODUCCION)
-- hash bcrypt de ejemplo, generar real en backend al desplegar
INSERT INTO usuarios (nombre, email, password_hash, rol) VALUES
('Administrador','admin@ptar.local','$2b$12$REEMPLAZAR_HASH_REAL','admin');
