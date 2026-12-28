from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.idols import router as idols_router
from app.db.connection import initialize_database

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROFILE_DIRECTORY = PROJECT_ROOT / "data" / "profiles"


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(idols_router)
app.mount(
    "/profiles",
    StaticFiles(directory=str(PROFILE_DIRECTORY)),
    name="profiles",
)
