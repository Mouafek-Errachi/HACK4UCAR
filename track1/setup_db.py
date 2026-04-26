"""
setup_db.py — Creates the university_kpi database and applies schema.sql.
Run once before run_pipeline.py.
"""
import os, sys
from pathlib import Path
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv
from rich import print as rprint

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASSWORD", "postgres")
DB_NAME = os.getenv("DB_NAME", "university_kpi")
SCHEMA  = Path(__file__).parent / "schema.sql"


def create_db():
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT,
                            user=DB_USER, password=DB_PASS, dbname="postgres")
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}'")
    if cur.fetchone():
        rprint(f"[yellow]Database '{DB_NAME}' already exists — skipping creation[/yellow]")
    else:
        cur.execute(f"CREATE DATABASE {DB_NAME}")
        rprint(f"[green]✓ Database '{DB_NAME}' created[/green]")
    cur.close(); conn.close()


def apply_schema():
    sql = SCHEMA.read_text(encoding="utf-8")
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT,
                            user=DB_USER, password=DB_PASS, dbname=DB_NAME)
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
        rprint("[green]✓ Schema applied[/green]")
    except Exception as e:
        conn.rollback()
        rprint(f"[red]Schema error (may already exist): {e}[/red]")
    finally:
        conn.close()


if __name__ == "__main__":
    rprint("\n[bold blue]Setting up database...[/bold blue]\n")
    create_db()
    apply_schema()
    rprint("\n[bold green]Database ready.[/bold green]\n")
