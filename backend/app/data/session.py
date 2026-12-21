from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from ..core.database import database_engine


@lru_cache(maxsize=1)
def api_engine() -> Engine:
    return database_engine()


def get_session() -> Iterator[Session]:
    with Session(api_engine(), expire_on_commit=False) as session:
        yield session
