"""Lógica de negocio para Eventos."""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database.models import Attendance, AttendanceStatus, Event, EventStatus


def list_events(session: Session, only_upcoming: bool = False) -> list[Event]:
    stmt = (
        select(Event)
        .options(selectinload(Event.attendances))
        .order_by(Event.start_at.desc())
    )
    events = list(session.scalars(stmt))
    if only_upcoming:
        now = datetime.now()
        events = [
            e for e in events
            if e.status not in (EventStatus.FINISHED, EventStatus.CANCELLED)
            and e.end_at >= now - timedelta(hours=6)
        ]
    return events


def get_event(session: Session, event_id: int) -> Event | None:
    return session.scalar(
        select(Event)
        .options(selectinload(Event.attendances).selectinload(Attendance.person))
        .where(Event.id == event_id)
    )


def validate_event(
    title: str, start_at: datetime, end_at: datetime, max_capacity: int | None,
) -> str | None:
    if not title.strip():
        return "El título es obligatorio."
    if end_at <= start_at:
        return "La fecha de fin debe ser posterior a la de inicio."
    if max_capacity is not None and max_capacity < 1:
        return "El aforo máximo debe ser al menos 1 (o vacío para sin límite)."
    return None


def create_event(session: Session, **fields) -> tuple[Event | None, str | None]:
    err = validate_event(
        fields["title"], fields["start_at"], fields["end_at"], fields.get("max_capacity")
    )
    if err:
        return None, err
    event = Event(**{k: (v.strip() if isinstance(v, str) else v) for k, v in fields.items()})
    session.add(event)
    session.commit()
    return event, None


def update_event(session: Session, event: Event, **fields) -> str | None:
    err = validate_event(
        fields["title"], fields["start_at"], fields["end_at"], fields.get("max_capacity")
    )
    if err:
        return err
    for k, v in fields.items():
        setattr(event, k, v.strip() if isinstance(v, str) else v)
    session.commit()
    return None


def delete_event(session: Session, event: Event) -> None:
    session.delete(event)
    session.commit()


def upcoming_events(session: Session, days: int = 7) -> list[Event]:
    now = datetime.now()
    limit = now + timedelta(days=days)
    stmt = (
        select(Event)
        .options(selectinload(Event.attendances))
        .where(Event.start_at >= now - timedelta(hours=6), Event.start_at <= limit)
        .where(Event.status.notin_([EventStatus.FINISHED, EventStatus.CANCELLED]))
        .order_by(Event.start_at)
    )
    return list(session.scalars(stmt))


def average_attendance_rate(session: Session) -> float:
    """Tasa media de asistencia (check-in / confirmados) sobre eventos finalizados."""
    events = [
        e for e in list_events(session)
        if e.status == EventStatus.FINISHED and e.confirmed_count > 0
    ]
    if not events:
        return 0.0
    return sum(e.attendance_rate for e in events) / len(events)


def count_upcoming(session: Session) -> int:
    return len(upcoming_events(session, days=30))
