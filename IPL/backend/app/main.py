"""Main FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.logger import logger
from app.ml.ai_engine import get_ai_engine
from app.routes import ai_analyst, players, predictions, tomorrow_match

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Pre-load ML models, SHAP explainer, and IPL knowledge base at startup."""
    get_ai_engine()
    logger.info("Startup complete: IPLAIEngine ready")
    yield


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title=settings.api_title,
        version=settings.api_version,
        description="IPL Match, Score, Chase & GenAI Tactical Analyst API",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )

    allowed_origins = list(settings.allowed_origins)
    if settings.frontend_url and settings.frontend_url not in allowed_origins:
        allowed_origins.append(settings.frontend_url)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint verifying loaded ML engine."""
        engine = get_ai_engine()
        return {
            "status": "healthy",
            "environment": settings.environment,
            "models_ready": bool(
                engine.winner_model and engine.score_model and engine.chase_model
            ),
            "total_matches_indexed": engine.kb.get("total_matches", 0),
        }

    @app.get("/api/version", tags=["Info"])
    async def version():
        """Get API version."""
        return {"version": settings.api_version, "name": settings.api_title}

    @app.exception_handler(Exception)
    async def generic_exception_handler(request, exc):
        logger.error(f"Unhandled exception: {str(exc)}", extra={"path": request.url.path})
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "type": type(exc).__name__},
        )

    app.include_router(predictions, prefix="/api", tags=["Predictions"])
    app.include_router(players, prefix="/api/players", tags=["Players"])
    app.include_router(ai_analyst, prefix="/api", tags=["AI Tactical Analyst"])
    app.include_router(tomorrow_match, tags=["Tomorrow Match Prediction"])

    logger.info("FastAPI application created successfully")
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.fastapi_host,
        port=settings.fastapi_port,
        reload=settings.debug,
    )
