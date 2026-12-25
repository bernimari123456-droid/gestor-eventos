"""Lógica de negocio para las secciones multimedia (Agencia / Capacitación)."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import MediaEntry
from database.session import data_dir

SECTIONS = {
    "agencia": "Agencia",
    "capacitacion": "Capacitación",
}

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".webm", ".m4v"}


def media_dir() -> Path:
    d = data_dir() / "media"
    d.mkdir(parents=True, exist_ok=True)
    return d


def import_media_file(src: str | Path) -> str | None:
    """Copia un archivo elegido por el usuario a la carpeta de medios.
    Devuelve el nombre de archivo almacenado (solo el nombre, no la ruta)."""
    src = Path(src)
    if not src.exists():
        return None
    stored = f"{uuid.uuid4().hex[:12]}_{src.name}"
    shutil.copy2(src, media_dir() / stored)
    return stored


def media_abs_path(stored_name: str) -> Path | None:
    if not stored_name:
        return None
    p = media_dir() / stored_name
    return p if p.exists() else None


def list_entries(session: Session, section: str) -> list[MediaEntry]:
    stmt = (
        select(MediaEntry)
        .where(MediaEntry.section == section)
        .order_by(MediaEntry.created_at.desc())
    )
    return list(session.scalars(stmt))


def create_entry(session: Session, section: str, title: str, description: str,
                 icon: str, image_file: str = "", video_file: str = "",
                 link: str = "", phone: str = "", email: str = "",
                 ref_id: str = "") -> tuple[MediaEntry | None, str | None]:
    if not title.strip():
        return None, "El título es obligatorio."
    if section not in SECTIONS:
        return None, "Sección no válida."
    entry = MediaEntry(
        section=section, title=title.strip(), description=description.strip(),
        icon=icon.strip() or "📄", image_file=image_file, video_file=video_file,
        link=link.strip(), phone=phone.strip(), email=email.strip(),
        ref_id=ref_id.strip(),
    )
    session.add(entry)
    session.commit()
    return entry, None


def update_entry(session: Session, entry: MediaEntry, title: str, description: str,
                 icon: str, image_file: str = "", video_file: str = "",
                 link: str = "", phone: str = "", email: str = "",
                 ref_id: str = "") -> str | None:
    if not title.strip():
        return "El título es obligatorio."
    entry.title = title.strip()
    entry.description = description.strip()
    entry.icon = icon.strip() or "📄"
    entry.image_file = image_file
    entry.video_file = video_file
    entry.link = link.strip()
    entry.phone = phone.strip()
    entry.email = email.strip()
    entry.ref_id = ref_id.strip()
    session.commit()
    return None


def delete_entry(session: Session, entry: MediaEntry) -> None:
    """Elimina la entrada y borra sus archivos multimedia asociados."""
    stored_names = [entry.image_file] + [
        n for n in (entry.video_file or "").split("|") if n
    ]
    for stored in stored_names:
        p = media_abs_path(stored)
        if p:
            try:
                p.unlink()
            except OSError:
                pass
    session.delete(entry)
    session.commit()
