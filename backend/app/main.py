"""
FAILSAFE Backend — Main Application
======================================
FastAPI entry point with route registration, CORS, and startup events.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.base import Base
from app.db.session import engine

# Import all models so they are registered with Base
from app.models.user import User
from app.models.student import Student
from app.models.prediction import Prediction
from app.models.intervention import Intervention

# Import routes
from app.api.v1.routes import auth, students, predictions, interventions, dashboard

# ─── Create tables ──────────────────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

# ─── App ────────────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "FAILSAFE — An early-warning system that predicts at-risk students "
        "using XGBoost ML, explains predictions with SHAP, and auto-generates "
        "personalised intervention plans."
    ),
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# ─── CORS ───────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Register Routes ───────────────────────────────────────────────────────
app.include_router(auth.router, prefix="/api/v1")
app.include_router(students.router, prefix="/api/v1")
app.include_router(predictions.router, prefix="/api/v1")
app.include_router(interventions.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")


# ─── Startup Event ─────────────────────────────────────────────────────────
@app.on_event("startup")
def startup_event():
    """Load ML model on startup."""
    from app.services.ml_service import load_model
    print("[STARTUP] Loading ML model...")
    success = load_model()
    if success:
        print("[STARTUP] ✅ ML model loaded successfully")
    else:
        print("[STARTUP] ⚠️  ML model failed to load — predictions will not work")


# ─── Root ───────────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
