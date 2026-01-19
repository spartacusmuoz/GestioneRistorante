from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_analytics import router as analytics_router
from app.api.routes_auth import router as auth_router
from app.api.routes_reservations import router as reservations_router
from app.api.routes_tables import router as tables_router
from app.api.routes_users import router as users_router
from app.core.config import settings
from app.db.base import Base
from app import models  # noqa: F401
from app.db.session import engine


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    # ✅ CORS (OBBLIGATORIO per il frontend Quasar)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:9000",
            "http://127.0.0.1:9000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def on_startup():
        # For the assessment we use auto-create. In production, use Alembic migrations.
        Base.metadata.create_all(bind=engine)

    app.include_router(auth_router)
    app.include_router(users_router)
    app.include_router(tables_router)
    app.include_router(reservations_router)
    app.include_router(analytics_router)

    return app


app = create_app()
