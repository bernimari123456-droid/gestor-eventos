"""Lógica de negocio para Personas."""
from __future__ import annotations

import re
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from database.models import Attendance, Event, Person

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def list_tags(session: Session) -> list[str]:
    tags: set[str] = set()
    for p in session.scalars(select(Person)):
        tags.update(p.tag_list)
    return sorted(tags)


def search_people(
    session: Session,
    query: str = "",
    tag: str | None = None,
) -> list[Person]:
    stmt = select(Person).order_by(Person.last_name, Person.first_name)
    if query:
        like = f"%{query.strip()}%"
        stmt = stmt.where(or_(
            Person.first_name.ilike(like),
            Person.last_name.ilike(like),
            Person.email.ilike(like),
            Person.company.ilike(like),
            Person.phone.ilike(like),
            Person.alias.ilike(like),
        ))
    people = list(session.scalars(stmt))
    if tag:
        people = [p for p in people if tag in p.tag_list]
    return people


def get_person(session: Session, person_id: int) -> Person | None:
    return session.get(Person, person_id)


def validate_person(
    first_name: str, last_name: str, email: str, phone: str,
    company: str, position: str, tags: str, notes: str, alias: str = "",
) -> str | None:
    """Devuelve un mensaje de error o None si los datos son válidos."""
    if not first_name.strip():
        return "El nombre es obligatorio."
    if not email.strip():
        return "El email es obligatorio."
    if not EMAIL_RE.match(email.strip()):
        return "El formato del email no es válido."
    if phone.strip() and not re.match(r"^[+\d\s()-]{6,}$", phone.strip()):
        return "El teléfono contiene caracteres no válidos."
    return None


def create_person(session: Session, **fields) -> tuple[Person | None, str | None]:
    err = validate_person(**fields)
    if err:
        return None, err
    email = fields["email"].strip().lower()
    if session.scalar(select(Person).where(Person.email == email)):
        return None, "Ya existe una persona con ese email."
    person = Person(**{k: (v.strip() if isinstance(v, str) else v) for k, v in fields.items()})
    person.email = email
    session.add(person)
    session.commit()
    return person, None


def update_person(session: Session, person: Person, **fields) -> str | None:
    err = validate_person(**fields)
    if err:
        return err
    email = fields["email"].strip().lower()
    clash = session.scalar(select(Person).where(Person.email == email, Person.id != person.id))
    if clash:
        return "Ya existe otra persona con ese email."
    for k, v in fields.items():
        setattr(person, k, v.strip() if isinstance(v, str) else v)
    person.email = email
    session.commit()
    return None


def delete_person(session: Session, person: Person) -> None:
    session.delete(person)
    session.commit()


def person_history(session: Session, person_id: int) -> list[Attendance]:
    stmt = (
        select(Attendance)
        .options(selectinload(Attendance.event))
        .where(Attendance.person_id == person_id)
        .order_by(Event.start_at.desc())
    )
    return list(session.scalars(stmt))


def count_people(session: Session) -> int:
    return session.scalar(select(func.count(Person.id))) or 0
