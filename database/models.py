"""Modelos SQLAlchemy para el gestor de eventos y personas."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# --- Constantes de dominio -------------------------------------------------

class EventStatus:
    DRAFT = "Borrador"
    PUBLISHED = "Publicado"
    ONGOING = "En curso"
    FINISHED = "Finalizado"
    CANCELLED = "Cancelado"

    ALL = [DRAFT, PUBLISHED, ONGOING, FINISHED, CANCELLED]


class AttendanceRole:
    ATTENDEE = "Asistente"
    SPEAKER = "Ponente"
    ORGANIZER = "Organizador"
    VIP = "Invitado VIP"

    ALL = [ATTENDEE, SPEAKER, ORGANIZER, VIP]


class AttendanceStatus:
    CONFIRMED = "Confirmado"
    PENDING = "Pendiente"
    CANCELLED = "Cancelado"

    ALL = [CONFIRMED, PENDING, CANCELLED]


class Base(DeclarativeBase):
    pass


class Person(Base):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(150), default="")
    alias: Mapped[str] = mapped_column(String(150), default="")
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(50), default="")
    company: Mapped[str] = mapped_column(String(150), default="")
    position: Mapped[str] = mapped_column(String(150), default="")
    tags: Mapped[str] = mapped_column(String(300), default="")  # CSV
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    attendances: Mapped[list["Attendance"]] = relationship(
        back_populates="person", cascade="all, delete-orphan"
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def tag_list(self) -> list[str]:
        return [t.strip() for t in self.tags.split(",") if t.strip()]


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    start_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    end_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    location: Mapped[str] = mapped_column(String(300), default="")
    is_online: Mapped[bool] = mapped_column(Boolean, default=False)
    max_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default=EventStatus.DRAFT)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    attendances: Mapped[list["Attendance"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )

    @property
    def confirmed_count(self) -> int:
        return sum(1 for a in self.attendances if a.status == AttendanceStatus.CONFIRMED)

    @property
    def checked_in_count(self) -> int:
        return sum(1 for a in self.attendances if a.checked_in)

    @property
    def occupancy_percent(self) -> float:
        if not self.max_capacity:
            return 0.0
        return min(100.0, 100.0 * self.confirmed_count / self.max_capacity)

    @property
    def attendance_rate(self) -> float:
        """Porcentaje de confirmados que hicieron check-in."""
        confirmed = self.confirmed_count
        if confirmed == 0:
            return 0.0
        return 100.0 * self.checked_in_count / confirmed


class Attendance(Base):
    """Relación muchos-a-muchos Persona <-> Evento con rol y estado."""

    __tablename__ = "attendances"
    __table_args__ = (UniqueConstraint("person_id", "event_id", name="uq_person_event"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id", ondelete="CASCADE"), nullable=False)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(30), default=AttendanceRole.ATTENDEE)
    status: Mapped[str] = mapped_column(String(30), default=AttendanceStatus.PENDING)
    checked_in: Mapped[bool] = mapped_column(Boolean, default=False)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    person: Mapped[Person] = relationship(back_populates="attendances")
    event: Mapped[Event] = relationship(back_populates="attendances")


class MediaEntry(Base):
    """Entrada de contenido multimedia para las secciones Agencia/Capacitación."""

    __tablename__ = "media_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    section: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    icon: Mapped[str] = mapped_column(String(20), default="📄")
    image_file: Mapped[str] = mapped_column(String(300), default="")   # nombre en carpeta media/
    video_file: Mapped[str] = mapped_column(String(300), default="")
    link: Mapped[str] = mapped_column(String(500), default="")         # URL externa
    phone: Mapped[str] = mapped_column(String(50), default="")
    email: Mapped[str] = mapped_column(String(200), default="")
    ref_id: Mapped[str] = mapped_column(String(50), default="")        # ID propio de la agencia
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
