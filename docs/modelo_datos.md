# Modelo de Datos — Sistema Experto PTAR

## Diagrama ER (resumen textual)

```
usuarios (1)───(N) analisis
                      │
                      ├──(N) analisis_valores ───(N) variables
                      │                              │
                      │                              └──(N) rangos_clasificacion
                      │
                      ├──(N) reglas_activadas ───(N) reglas_combinacion
                      │
                      └──(1) resultados
```

## Tablas

### usuarios
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| nombre | VARCHAR(120) | NOT NULL |
| email | VARCHAR(150) | UNIQUE, NOT NULL |
| password_hash | VARCHAR(255) | NOT NULL |
| rol | VARCHAR(20) | NOT NULL, CHECK IN ('admin','operador','consultor') |
| activo | BOOLEAN | DEFAULT TRUE |
| creado_en | TIMESTAMP | DEFAULT now() |

### variables
Catálogo de variables de entrada (pH, Turbidez, SST, SDT, Hierro). Parametrizable.
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| codigo | VARCHAR(30) | UNIQUE, NOT NULL (ej. 'PH','TURBIDEZ','SST','SDT','HIERRO') |
| nombre | VARCHAR(100) | NOT NULL |
| unidad | VARCHAR(20) | (NTU, mg/L, escala) |
| orden_prioridad | INT | NOT NULL — desempate (pH=1, SDT=2, Hierro=2, Turbidez=3, SST=3) |
| activo | BOOLEAN | DEFAULT TRUE |

### rangos_clasificacion
Rangos por variable (Bajo/Medio/Alto/Crítico) con peso.
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| variable_id | INT | FK → variables.id |
| nivel | VARCHAR(20) | NOT NULL ('Bajo','Medio','Alto','Critico','Acido','Optimo','Basico'...) |
| valor_min | NUMERIC(10,3) | NULL = sin límite inferior |
| valor_max | NUMERIC(10,3) | NULL = sin límite superior |
| peso | INT | NOT NULL CHECK (1-5) |
| etiqueta_escala | VARCHAR(20) | ('Muy bajo'..'Crítico') |

UNIQUE(variable_id, nivel)
INDEX (variable_id, valor_min, valor_max)

### productos
Catálogo de productos químicos.
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| nombre | VARCHAR(100) | UNIQUE NOT NULL |
| tipo | VARCHAR(20) | NOT NULL CHECK IN ('coagulante','floculante','oxidante','regulador_ph') |
| descripcion | TEXT | |

### reglas_individuales
Reglas por rango simple de variable → producto sugerido (hoja "Información").
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| rango_id | INT | FK → rangos_clasificacion.id |
| producto_id | INT | FK → productos.id |
| tipo_producto | VARCHAR(20) | ('coagulante','floculante','oxidante','regulador_ph') |
| es_opcional | BOOLEAN | DEFAULT FALSE |
| aplica | BOOLEAN | DEFAULT TRUE (FALSE = "no aplica"/"no necesita") |

### reglas_combinacion
Reglas multivariable parametrizables (hoja "Clasificaciones").
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| codigo | VARCHAR(50) | UNIQUE NOT NULL (ej. 'COAG_01'..'COAG_07','FLOC_01'..'FLOC_04','OXID_01'..'OXID_03') |
| descripcion | TEXT | NOT NULL (ej. 'pH ácido') |
| tipo_producto | VARCHAR(20) | NOT NULL |
| producto_id | INT | FK → productos.id |
| peso | INT | NOT NULL |
| es_dominante | BOOLEAN | DEFAULT FALSE (pH ácido/básico = TRUE) |
| activo | BOOLEAN | DEFAULT TRUE |

### reglas_combinacion_condiciones
Condiciones (variable+nivel) que deben cumplirse para activar una regla_combinacion (relación N:M, todas deben cumplirse = AND).
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| regla_id | INT | FK → reglas_combinacion.id |
| variable_id | INT | FK → variables.id |
| nivel_requerido | VARCHAR(20) | NOT NULL |

UNIQUE(regla_id, variable_id)

### analisis
Registro de cada análisis ingresado.
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| usuario_id | INT | FK → usuarios.id |
| fecha_hora | TIMESTAMP | DEFAULT now() |
| observaciones | TEXT | NULL |

### analisis_valores
Valores ingresados + clasificación calculada por variable.
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| analisis_id | INT | FK → analisis.id |
| variable_id | INT | FK → variables.id |
| valor_ingresado | NUMERIC(10,3) | NOT NULL |
| rango_id | INT | FK → rangos_clasificacion.id (clasificación resultante) |
| peso | INT | NOT NULL (copiado del rango, trazabilidad histórica) |

UNIQUE(analisis_id, variable_id)

### analisis_reglas_activadas
Trazabilidad: qué reglas se activaron por análisis.
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| analisis_id | INT | FK → analisis.id |
| regla_combinacion_id | INT | FK → reglas_combinacion.id (NULL si es regla individual) |
| regla_individual_id | INT | FK → reglas_individuales.id (NULL si es combinación) |
| peso_aplicado | INT | NOT NULL |

### resultados
Resultado final por análisis (1:1).
| Campo | Tipo | Restricción |
|---|---|---|
| id | SERIAL | PK |
| analisis_id | INT | FK → analisis.id, UNIQUE |
| coagulante_id | INT | FK → productos.id NULL |
| floculante_id | INT | FK → productos.id NULL |
| oxidante_id | INT | FK → productos.id NULL |
| requiere_ajuste_ph | BOOLEAN | NOT NULL |
| regulador_ph_id | INT | FK → productos.id NULL |
| justificacion | TEXT | NOT NULL |
| nivel_confianza | VARCHAR(10) | CHECK IN ('Alto','Medio','Bajo') |
| ph_dominante | BOOLEAN | NOT NULL — indica si se aplicó lógica jerárquica de pH |

## Índices clave
- idx_analisis_fecha (analisis.fecha_hora)
- idx_analisis_valores_analisis (analisis_valores.analisis_id)
- idx_rangos_variable (rangos_clasificacion.variable_id)
- idx_reglas_cond_regla (reglas_combinacion_condiciones.regla_id)

## Notas de diseño
- Todo el motor de reglas (rangos, pesos, reglas de combinación y sus condiciones) vive en BD → editable por Admin sin tocar código.
- `orden_prioridad` en `variables` implementa el desempate jerárquico (pH=1 dominante).
- `es_dominante` en `reglas_combinacion` marca las reglas de pH (ácido/básico) que tienen prioridad sobre multicriterio.
