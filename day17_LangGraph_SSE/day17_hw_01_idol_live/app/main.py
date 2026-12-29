from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.auth import router as auth_router
from app.api.fan import router as fan_router
from app.api.idols import router as idols_router
from app.api.manager import router as manager_router
from app.api.posts import router as posts_router
from app.db.connection import initialize_database
from app.services.auth_service import ensure_manager_account

PROJECT_ROOT = Path(__file__).resolve().parents[1]
logging.basicConfig(level=logging.INFO)
PROFILE_DIRECTORY = PROJECT_ROOT / "data" / "profiles"
PHOTO_DIRECTORY = PROJECT_ROOT / "photos"
PHOTO_DIRECTORY.mkdir(exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    ensure_manager_account()
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(auth_router)
app.include_router(idols_router)
app.include_router(fan_router)
app.include_router(manager_router)
app.include_router(posts_router)
app.mount(
    "/profiles",
    StaticFiles(directory=str(PROFILE_DIRECTORY)),
    name="profiles",
)
app.mount("/photos", StaticFiles(directory=str(PHOTO_DIRECTORY)), name="photos")
