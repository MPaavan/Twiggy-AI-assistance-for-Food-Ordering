import logging

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(
    settings.database_url, pool_pre_ping=True, connect_args={} if settings.database_url.startswith("sqlite") else {"connect_timeout": 5}
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def database_is_up() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        logger.exception("Database check failed")
        return False
