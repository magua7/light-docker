from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database.session import dispose_database_engines, initialize_auth_database
from app.routers.auth import router as auth_router
from app.routers.dashboard import router as dashboard_router
from app.routers.files import router as files_router
from app.routers.health import router as health_router
from app.routers.tasks import router as tasks_router
from app.routers.warnings import router as warnings_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_auth_database()
    try:
        yield
    finally:
        dispose_database_engines()


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(files_router, prefix=settings.api_prefix)
app.include_router(tasks_router, prefix=settings.api_prefix)
app.include_router(dashboard_router, prefix=settings.api_prefix)
app.include_router(warnings_router, prefix=settings.api_prefix)
