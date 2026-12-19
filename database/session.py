"""Conexión a la base de datos SQLite."""
from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from pathlib import Path

from platformdirs import user_data_dir
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base

APP_NAME = "GestorEventos"


def data_dir() -> Path:
    """Carpeta de datos persistente.

    - Empaquetado (PyInstaller): %APPDATA%/GestorEventos (Windows).
    - Desarrollo: ./data junto al proyecto.
    """
    if getattr(sys, "frozen", False):
        return Path(user_data_dir(APP_NAME, appauthor=False))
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


def init_db() -> None:
    Base.metadata.create_all(get_engine())


def backup_path() -> Path:
    return data_dir() / "backups"
