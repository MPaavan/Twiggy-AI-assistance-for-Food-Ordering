from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from starlette.routing import Route
from app import agent, mcp_server
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.api import health, routes
from app.services.commerce import Rejected
from app import groups

@asynccontextmanager
async def lifespan(app):
    app.state.mcp = mcp_server.build()
    async with mcp_server.server.session_manager.run():
        yield

app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
app.router.routes.append(Route("/mcp", mcp_server.Endpoint()))
app.include_router(health.router)
app.include_router(routes.router)
app.include_router(groups.router)
app.include_router(agent.router)

@app.exception_handler(Rejected)
def rejected(request, error):
    return JSONResponse({"detail": str(error)}, status_code=400)

dist = Path(__file__).parents[2] / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
