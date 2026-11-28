from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from app.api.auth import router as auth_router
from app.api.agent import router as agent_router
from app.api.manager import router as manager_router
from app.api.parent import router as parent_router
from app.api.notifications import router as notifications_router
from app.jobs.scheduler import start_scheduler, shutdown_scheduler
from app.security.handlers import register_exception_handlers

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Démarrage du scheduler de surveillance
    start_scheduler()
    yield
    shutdown_scheduler()

app = FastAPI(
    title="SchoolLogs — Suivi des passages",
    version="1.0.0",
    lifespan=lifespan
)

register_exception_handlers(app)

# Configuration CORS pour le frontend React Vite
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# En-têtes de sécurité stricts (CSP, X-Frame-Options, X-Content-Type-Options, etc.)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    return response

# Gestionnaire uniforme des erreurs de validation (422 -> format standardisé)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"erreur": {"code": "donnees_invalides", "message": "Les données envoyées sont invalides.", "details": exc.errors()}}
    )

# Montage des routeurs
app.include_router(auth_router)
app.include_router(agent_router)
app.include_router(manager_router)
app.include_router(parent_router)
app.include_router(notifications_router)

@app.get("/health")
def health_check():
    return {"statut": "ok"}
