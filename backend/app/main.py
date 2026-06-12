from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, analisis, dashboard, reportes

app = FastAPI(
    title="Sistema Experto PTAR",
    description="API para recomendación automática de tratamiento fisicoquímico de aguas residuales",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # restringir en producción al dominio del frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(analisis.router)
app.include_router(dashboard.router)
app.include_router(reportes.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
