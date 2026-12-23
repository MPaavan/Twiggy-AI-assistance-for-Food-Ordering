from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.api import health, routes
from app.services.commerce import Rejected

app = FastAPI(title="Twiggy Genie")
app.include_router(health.router)
app.include_router(routes.router)

@app.exception_handler(Rejected)
def rejected(request, error):
    return JSONResponse({"detail": str(error)}, status_code=400)

dist = Path(__file__).parents[2] / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
