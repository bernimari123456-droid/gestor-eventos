"""Datos de ejemplo realistas para que la app no se abra vacía."""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy import func, select

from .models import Attendance, AttendanceRole, AttendanceStatus, Event, EventStatus, Person
from .session import get_session, init_db

random.seed(42)

NICKNAMES = ["Mari", "Pepe", "Carmen", "Toño", "Lau", "Pedrito", "Anita",
             "Paco", "Isa", "Javi", "Elena", "Miguel", "Sofi", "Dieguito", "Luz"]

FIRST_NAMES = [
    "María", "José", "Carmen", "Antonio", "Laura", "Pedro", "Ana", "Francisco",
    "Isabel", "Javier", "Elena", "Miguel", "Sofía", "Diego", "Lucía",
]
LAST_NAMES = [
    "García López", "Fernández Ruiz", "Martínez Díaz", "González Soto",
    "Rodríguez Vega", "López Torres", "Hernández Gil", "Pérez Moreno",
    "Sánchez Navarro", "Ramírez León", "Torres Gil", "Flores Rojas",
    "Rivera Méndez", "Gómez Castillo", "Díaz Ortega",
]
COMPANIES = [
    ("TechNova", "Desarrolladora"), ("Grupo Andamio", "Gerente de proyecto"),
    ("NubeViva", "Product Manager"), ("Estudio Bruma", "Diseñadora UX"),
    ("Logística Sur", "Director comercial"), ("BioSalud", "Investigadora"),
    ("FinanciaPro", "Analista financiero"), ("EcoPack", "Responsable de RRHH"),
    ("VíaDigital", "CTO"), ("ClimaWorks", "Científica de datos"),
    ("ArteK", "Artista"), ("CiberShield", "Especialista en seguridad"),
    ("AlmaViva", "Coach"), ("PazCafé", "Propietaria"), ("OrbitMedia", "Community manager"),
]
TAGS = ["VIP", "Ponente", "Cliente", "Staff", "Prensa", "Amigo"]

EVENT_TEMPLATES = [
    ("Workshop: PySide6 para principiantes", "Introducción práctica a interfaces de escritorio con Qt6.", -10, 3, 20, False, EventStatus.FINISHED),
    ("Conferencia Anual de Innovación 2026", "Charlas sobre IA, producto y cultura empresarial.", 6, 8, 250, False, EventStatus.PUBLISHED),
    ("Meetup: Community Building", "Encuentro informal de la comunidad de producto.", 2, 5, 60, True, EventStatus.PUBLISHED),
    ("Hackathon Verde — 48h", "Maratón de desarrollo para proyectos sostenibles.", 14, 16, 40, False, EventStatus.DRAFT),
    ("Webinar: Exportación de datos con pandas", "Sesión online sobre análisis y exportación de datos.", -3, -3, 100, True, EventStatus.FINISHED),
]


def seed_if_empty() -> bool:
    """Carga datos de ejemplo solo si la base de datos está vacía. Devuelve True si sembró."""
    init_db()
    with get_session() as s:
        if s.query(Person).count() > 0 or s.query(Event).count() > 0:
            return False

        people = []
        for i in range(15):
            first, last = FIRST_NAMES[i], LAST_NAMES[i]
            company, position = COMPANIES[i]
            n_tags = random.randint(1, 3)
            tags = ", ".join(random.sample(TAGS, n_tags))
            p = Person(
                first_name=first,
                last_name=last,
                alias=NICKNAMES[i],
                email=f"{first.lower()}.{last.split()[0].lower()}@ejemplo.com",
                phone=f"+34 6{i:02d} {random.randint(100,999)} {random.randint(100,999)}",
                company=company,
                position=position,
                tags=tags,
                notes=random.choice([
                    "", "Contactar antes del evento.", "Prefiere comunicación por email.",
                    "Trajo equipo propio la última vez.", "Alergias: frutos secos.",
                ]),
            )
            people.append(p)
        s.add_all(people)
        s.flush()

        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        events = []
        for title, desc, d_start, d_end, capacity, online, status in EVENT_TEMPLATES:
            start = (now + timedelta(days=d_start)).replace(hour=18)
            end = (now + timedelta(days=d_end)).replace(hour=22 if d_end == d_start else 20)
            e = Event(
                title=title,
                description=desc,
                start_at=start,
                end_at=end,
                location="https://meet.example.com/room" if online else random.choice([
                    "Auditorio Principal, Madrid", "Coworking La Nave, Barcelona",
                    "Hotel Palas Atenea, Valencia", "Centro de Convenciones Sur, Sevilla",
                ]),
                is_online=online,
                max_capacity=capacity,
                status=status,
            )
            events.append(e)
        s.add_all(events)
        s.flush()

        statuses = [AttendanceStatus.CONFIRMED, AttendanceStatus.CONFIRMED,
                    AttendanceStatus.PENDING, AttendanceStatus.CANCELLED]
        roles = [AttendanceRole.ATTENDEE, AttendanceRole.SPEAKER,
                 AttendanceRole.ORGANIZER, AttendanceRole.VIP]
        for e in events:
            # El ponente y organizador están casi siempre
            picks = random.sample(people, k=min(len(people), e.max_capacity))
            for idx, p in enumerate(picks):
                role = roles[0]
                if idx == 0:
                    role = AttendanceRole.SPEAKER
                elif idx == 1:
                    role = AttendanceRole.ORGANIZER
                elif idx % 7 == 0:
                    role = AttendanceRole.VIP
                st = random.choice(statuses) if e.status == EventStatus.PUBLISHED else \
                     (AttendanceStatus.CONFIRMED if random.random() < 0.8 else AttendanceStatus.PENDING)
                checked = st == AttendanceStatus.CONFIRMED and e.status == EventStatus.FINISHED and random.random() < 0.75
                s.add(Attendance(
                    person=p, event=e, role=role, status=st, checked_in=checked,
                    checked_in_at=e.end_at + timedelta(minutes=5) if checked else None,
                ))
        return True


def main() -> None:
    seeded = seed_if_empty()
    print("Datos de ejemplo cargados." if seeded else "La base de datos ya tenía datos; no se hizo nada.")


if __name__ == "__main__":
    main()
