"""Lógica de negocio para Asistencia (relación Persona <-> Evento)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from database.models import Attendance, AttendanceRole, AttendanceStatus, Event, Person


def list_attendees(session: Session, event_id: int) -> list[Attendance]:
    stmt = (
        select(Attendance)
        .options(selectinload(Attendance.person))
        .where(Attendance.event_id == event_id)
        .order_by(Person.last_name, Person.first_name)
    )
    return list(session.scalars(stmt))


def get_attendance(session: Session, attendance_id: int) -> Attendance | None:
    return session.get(Attendance, attendance_id)


def find_attendance(session: Session, person_id: int, event_id: int) -> Attendance | None:
    return session.scalar(
        select(Attendance).where(
            Attendance.person_id == person_id,
            Attendance.event_id == event_id,
        )
    )


def add_person_to_event(
    session: Session, person: Person, event: Event,
    role: str = AttendanceRole.ATTENDEE,
    status: str = AttendanceStatus.PENDING,
) -> tuple[Attendance | None, str | None]:
    if role not in AttendanceRole.ALL:
        return None, "Rol no válido."
    if status not in AttendanceStatus.ALL:
        return None, "Estado no válido."
    if find_attendance(session, person.id, event.id):
        return None, "Esta persona ya está en el evento."
    if event.max_capacity and event.confirmed_count >= event.max_capacity \
            and status == AttendanceStatus.CONFIRMED:
        return None, f"El evento ha alcanzado su aforo máximo ({event.max_capacity})."
    att = Attendance(person_id=person.id, event_id=event.id, role=role, status=status)
    session.add(att)
    session.commit()
    return att, None


def update_attendance(session: Session, att: Attendance, role: str, status: str) -> str | None:
    if role not in AttendanceRole.ALL:
        return "Rol no válido."
    if status not in AttendanceStatus.ALL:
        return "Estado no válido."
    att.role = role
    att.status = status
    session.commit()
    return None


def remove_attendee(session: Session, att: Attendance) -> None:
    session.delete(att)
    session.commit()


def toggle_check_in(session: Session, att: Attendance) -> bool:
    """Alterna la asistencia real. Devuelve el nuevo estado."""
    if att.checked_in:
        att.checked_in = False
        att.checked_in_at = None
    else:
        att.checked_in = True
        att.checked_in_at = datetime.now()
        if att.status == AttendanceStatus.PENDING:
            att.status = AttendanceStatus.CONFIRMED
    session.commit()
    return att.checked_in


def quick_create_person(session: Session, first_name: str, last_name: str, email: str) -> tuple[Person | None, str | None]:
    from controllers.people import create_person
    return create_person(
        session,
        first_name=first_name, last_name=last_name, email=email,
        phone="", company="", position="", tags="", notes="", alias="",
    )
