"""Lógica de negocio Android: entradas multimedia y eventos."""
from __future__ import annotations

import shutil
import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database.models import Attendance, Event, EventStatus, MediaEntry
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


# --- Entradas multimedia ----------------------------------------------------

def list_entries(session: Session, section: str) -> list[MediaEntry]:
    return list(session.scalars(
        select(MediaEntry).where(MediaEntry.section == section)
        .order_by(MediaEntry.created_at.desc())
    ))


def create_entry(session: Session, section: str, title: str, description: str,
                 icon: str, image_file: str = "", video_file: str = "",
                 link: str = "", phone: str = "", email: str = "",
                 ref_id: str = "") -> MediaEntry | None:
    if not title.strip() or section not in SECTIONS:
        return None
    e = MediaEntry(
        section=section, title=title.strip(), description=description.strip(),
        icon=icon.strip() or "📄", image_file=image_file, video_file=video_file,
        link=link.strip(), phone=phone.strip(), email=email.strip(),
        ref_id=ref_id.strip(),
    )
    session.add(e)
    session.commit()
    return e


def update_entry(session: Session, entry: MediaEntry, title: str, description: str,
                 icon: str, image_file: str = "", video_file: str = "",
                 link: str = "", phone: str = "", email: str = "",
                 ref_id: str = "") -> None:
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


def delete_entry(session: Session, entry: MediaEntry) -> None:
    for stored in (entry.image_file, entry.video_file):
        p = media_abs_path(stored)
        if p:
            try:
                p.unlink()
            except OSError:
                pass
    session.delete(entry)
    session.commit()


# --- Eventos ----------------------------------------------------------------

def list_events(session: Session) -> list[Event]:
    return list(session.scalars(
        select(Event).options(selectinload(Event.attendances))
        .order_by(Event.start_at.desc())
    ))


def get_event(session: Session, event_id: int) -> Event | None:
    return session.scalar(
        select(Event).options(selectinload(Event.attendances).selectinload(Attendance.person))
        .where(Event.id == event_id)
    )


def create_event(session: Session, title: str, description: str,
                 start_at: datetime, end_at: datetime, location: str,
                 is_online: bool, max_capacity: int | None,
                 status: str) -> Event | None:
    if not title.strip() or end_at <= start_at:
        return None
    e = Event(
        title=title.strip(), description=description.strip(),
        start_at=start_at, end_at=end_at, location=location.strip(),
        is_online=is_online, max_capacity=max_capacity or None, status=status,
    )
    session.add(e)
    session.commit()
    return e


def update_event(session: Session, event: Event, title: str, description: str,
                 start_at: datetime, end_at: datetime, location: str,
                 is_online: bool, max_capacity: int | None,
                 status: str) -> None:
    event.title = title.strip()
    event.description = description.strip()
    event.start_at = start_at
    event.end_at = end_at
    event.location = location.strip()
    event.is_online = is_online
    event.max_capacity = max_capacity or None
    event.status = status
    session.commit()


def delete_event(session: Session, event: Event) -> None:
    session.delete(event)
    session.commit()


def parse_dt(text: str) -> datetime | None:
    for fmt in ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            continue
    return None
