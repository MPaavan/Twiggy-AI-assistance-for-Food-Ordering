from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.core import db

router = APIRouter(prefix="/api", tags=["health"])


class Health(BaseModel):
    api: str
    database: str


@router.get("/health", response_model=Health)
def health(response: Response) -> Health:
    up = db.database_is_up()
    if not up:
        response.status_code = 503
    return Health(api="ok", database="ok" if up else "down")
