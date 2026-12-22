from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.api import health

app = FastAPI(title="Twiggy Genie")
app.include_router(health.router)
dist = Path(__file__).parents[2] / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
