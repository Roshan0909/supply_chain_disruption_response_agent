"""Supply Chain Disruption Response Agent - Core Application Entrypoint.

BRD Version 1.3 Compliant.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal
from backend.app.services.user_service import seed_default_users
from backend.app.services.seed_data import seed_synthetic_data
from backend.app.api import auth, disruptions


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context: initialize database and seed demo users and synthetic entities."""
    # Create all database tables
    Base.metadata.create_all(bind=engine)
    
    # Seed default demonstration accounts for all 5 roles
    db = SessionLocal()
    try:
        seed_default_users(db)
        seed_synthetic_data(db)
    finally:
        db.close()
    
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Evidence-Grounded, Human-Controlled RAG and Agentic AI workflow "
        "for Supply Chain Disruption Response (BRD v1.3)."
    ),
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# CORS configuration for modern responsive frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth.router)
app.include_router(disruptions.router)


@app.get("/health", tags=["System"])
def health_check():
    """Health check endpoint to verify backend operational readiness."""
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "embedding_model": settings.EMBEDDING_MODEL_NAME,
        "top_k_chunks": settings.TOP_K_CHUNKS,
    }


@app.get("/api/v1/system/info", tags=["System"])
def system_info():
    """Returns application configuration metadata conforming to BRD section 8 & 10."""
    return {
        "brd_version": "1.3",
        "brd_title": "Supply Chain Disruption Response Agent",
        "mandatory_nodes": [
            "Signal Intake Node",
            "Supplier Context Node",
            "Policy Retrieval Node",
            "Scenario Generation Node",
            "Constraint Validation Node",
            "Risk Comparison Node",
            "Manager Approval Node",
            "Reporting Node",
        ],
        "mandatory_roles": [
            "Business User / Reviewer",
            "Supply-Chain Manager",
            "Domain Expert",
            "Administrator",
            "Compliance / Safety Reviewer",
        ],
        "deterministic_constraints": [
            "stock (available quantity meets required demand)",
            "lead time (delivery within required date)",
            "spend limit (total cost within approved limit)",
            "supplier allowlist (supplier is on approved list)",
        ],
        "max_latency_target_seconds": settings.MAX_LATENCY_SECONDS,
    }
