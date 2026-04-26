from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

import pandas as pd
import psycopg

from src.config import settings


@contextmanager
def connection() -> Generator:
    with psycopg.connect(settings.database_url) as conn:
        yield conn


def fetch_df(query: str, params: tuple | None = None) -> pd.DataFrame:
    with connection() as conn:
        return pd.read_sql_query(query, conn, params=params)


def execute(query: str, params: tuple | None = None) -> None:
    with connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
        conn.commit()

