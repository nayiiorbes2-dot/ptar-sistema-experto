# Sistema Experto PTAR — Recomendación de Tratamiento Fisicoquímico

## Estructura del proyecto

```
ptar/
├── backend/          # FastAPI + SQLAlchemy + motor de reglas
│   ├── app/
│   │   ├── core/         # config, seguridad/JWT
│   │   ├── models/        # modelos ORM
│   │   ├── schemas/        # esquemas Pydantic
│   │   ├── services/       # motor_reglas.py (sistema experto)
│   │   └── routers/        # auth, analisis, dashboard, reportes
│   ├── tests/validacion_motor.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/         # Next.js 14 + TypeScript + Tailwind
│   └── src/app/{login,analisis,historial,dashboard}
├── db/schema.sql     # DDL + seed completo
├── docs/
│   ├── modelo_datos.md
│   └── guia_despliegue.md
└── docker-compose.yml
```

## Ejecución local

```bash
docker compose up --build
```

- Backend: http://localhost:8000/docs
- Frontend: http://localhost:3000
- DB: localhost:5432 (postgres/postgres/ptar)

Primer login: crear hash bcrypt para el usuario admin y actualizarlo en la tabla `usuarios` (ver `docs/guia_despliegue.md`).

## Resumen funcional

- **Clasificación automática** de pH, Turbidez, SST, SDT y Hierro según rangos parametrizables en BD (incluye niveles Crítico).
- **Motor de reglas** con lógica jerárquica: pH dominante en condiciones no óptimas (ácido/básico), análisis multicriterio por carga contaminante cuando pH está en rango óptimo, desempates por prioridad de variable.
- **Trazabilidad completa**: cada análisis guarda valores, clasificaciones, pesos, reglas activadas y resultado final.
- **Reportes** PDF y Excel descargables por análisis.
- **Dashboard** con totales, promedios de variables, distribución de confianza y productos más recomendados.
- **Roles**: admin (gestiona usuarios), operador (registra análisis), consultor (solo lectura de historial/dashboard).

---

## Propuesta de Mejora Técnica y Científica del Modelo de Decisión

Para aumentar precisión y robustez del sistema experto, se proponen las siguientes mejoras evolutivas:

### 1. Modelo de pesos continuo en lugar de categórico
Actualmente los pesos son enteros fijos (1-5) por rango discreto. Una mejora sería usar **funciones de pertenencia difusas (fuzzy logic)**, donde el peso de una variable varía continuamente dentro de un rango (ej. pH=6.2 tiene 80% pertenencia a "Óptimo" y 20% a "Ácido"). Esto evita saltos abruptos de decisión cerca de los límites de rango y permite recomendaciones híbridas (mezcla de dos coagulantes en proporciones).

### 2. Ponderación dinámica basada en retroalimentación histórica
Incorporar un módulo de **aprendizaje supervisado ligero** (ej. regresión logística o árbol de decisión) entrenado con los resultados históricos de `analisis` + retroalimentación del operador (¿la recomendación funcionó?). Los pesos de las reglas en `reglas_combinacion` podrían ajustarse periódicamente según efectividad real, sin perder la trazabilidad ni la explicabilidad del sistema basado en reglas.

### 3. Variables adicionales recomendadas
El modelo actual cubre parámetros fisicoquímicos básicos pero podría enriquecerse con:
- **DQO/DBO** (demanda química/biológica de oxígeno) — crítico para decidir tratamiento biológico vs fisicoquímico.
- **Conductividad eléctrica** — complementa SDT y ayuda a detectar contaminación salina.
- **Temperatura** — afecta la cinética de coagulación-floculación y dosis óptimas.
- **Alcalinidad** — determina capacidad buffer y dosis real de regulador de pH (no solo dirección del ajuste).

### 4. Cálculo de dosis sugerida (no solo producto)
Actualmente el sistema recomienda *qué producto* usar, pero no *cuánto*. Incorporar fórmulas de jar-test estandarizadas (curvas dosis-respuesta por tipo de agua) permitiría generar un rango de dosis sugerida (mg/L) por producto, validable luego en laboratorio.

### 5. Validación cruzada de reglas mediante simulación Monte Carlo
Antes de poner en producción cambios en `reglas_combinacion`, ejecutar una batería de simulaciones con combinaciones aleatorias de variables dentro de rangos realistas, comparando resultados nuevos vs anteriores, para detectar reglas que generen recomendaciones contradictorias o "huecos" como el detectado en el Ejemplo 3 (COAG_03B).

### 6. Nivel de confianza probabilístico
Evolucionar el cálculo actual (Alto/Medio/Bajo basado en heurísticas) hacia un **score 0-100%** basado en: (a) número de reglas coincidentes, (b) margen entre el peso ganador y el segundo lugar, (c) cercanía del valor de entrada a los límites de su rango (penalizando valores "frontera").

### 7. Auditoría y versión de reglas
Dado que las reglas viven en BD y son editables por Admin, agregar una tabla `reglas_historial` que registre cambios (quién, cuándo, qué regla, valor anterior/nuevo), permitiendo análisis retrospectivo de cómo evolucionó el criterio del sistema y reproducibilidad de análisis antiguos con las reglas vigentes en su momento.

### 8. Integración de normativa ambiental local
Agregar tabla `limites_normativos` (por parámetro y tipo de cuerpo receptor) para que el sistema, además de recomendar tratamiento, indique si el agua tratada estimada cumpliría con la normativa aplicable (ej. Resolución 0631 de 2015 en Colombia), añadiendo una capa de cumplimiento regulatorio a la justificación técnica.
