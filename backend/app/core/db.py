import logging

import ssl
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

url = make_url(settings.database_url)
args = {}
if url.drivername == "postgresql+pg8000":
    args["timeout"] = 10
    if url.query.get("sslmode") == "require":  # Neon needs TLS
        args["ssl_context"] = ssl.create_default_context()
    url = url.set(query={})
engine = create_engine(url, pool_pre_ping=True, connect_args=args)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def database_is_up() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        logger.exception("Database check failed")
        return False
