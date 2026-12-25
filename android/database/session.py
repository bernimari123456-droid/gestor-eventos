"""Conexión SQLite para Android (Kivy / python-for-android)."""
from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base

APP_NAME = "GestorEventos"


def data_dir() -> Path:
    """Carpeta de datos escribible.

    - Android (python-for-android): ANDROID_PRIVATE (privado de la app).
    - Escritorio/desarrollo: ./data junto al proyecto.
    """
    priv = os.environ.get("ANDROID_PRIVATE")
    if priv:
        return Path(priv)
    return Path(__file__).resolve().parent.parent / "data"


def db_path() -> Path:
    return data_dir() / "eventos.db"


_engine: Engine | None = None
_SessionFactory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        path = db_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(
            f"sqlite:///{path}",
            connect_args={"check_same_thread": False},
            echo=False,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _SessionFactory


@contextmanager
def get_session() -> Session:
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


MIGRATIONS = {
    "media_entries": [
        ("link", "VARCHAR(500) DEFAULT ''"),
        ("phone", "VARCHAR(50) DEFAULT ''"),
        ("email", "VARCHAR(200) DEFAULT ''"),
        ("ref_id", "VARCHAR(50) DEFAULT ''"),
    ],
    "people": [("alias", "VARCHAR(150) DEFAULT ''")],
}


def init_db() -> None:
    Base.metadata.create_all(get_engine())
    _ensure_columns()


def _ensure_columns() -> None:
    with get_engine().begin() as conn:
        for table, new_cols in MIGRATIONS.items():
            try:
                cols = {
                    row[1] for row in
                    conn.exec_driver_sql(f"PRAGMA table_info({table})")
                }
                for col_name, col_def in new_cols:
                    if cols and col_name not in cols:
                        conn.exec_driver_sql(
                            f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"
                        )
            except Exception:
                pass


def seed_events() -> None:
    """Datos de ejemplo mínimos: 3 eventos si la tabla está vacía."""
    from datetime import datetime, timedelta
    from sqlalchemy import select
    from .models import Event, EventStatus

    with get_session() as s:
        if s.scalar(select(Event.id).limit(1)):
            return
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        samples = [
            ("Taller de fotografía móvil", "Sesión práctica de foto y vídeo con el móvil.", 2, 4, "Auditorio A", False, EventStatus.PUBLISHED),
            ("Charla: Marketing digital", "Estrategias básicas para redes sociales.", 5, 7, "Online — Meet", True, EventStatus.PUBLISHED),
            ("Encuentro deNetworking", "Café y networking informal.", 9, 10, "Terraza Centro", False, EventStatus.DRAFT),
        ]
        for title, desc, d1, d2, loc, online, status in samples:
            s.add(Event(
                title=title, description=desc,
                start_at=(now + timedelta(days=d1)).replace(hour=18),
                end_at=(now + timedelta(days=d2)).replace(hour=20),
                location=loc, is_online=online, max_capacity=30, status=status,
            ))
