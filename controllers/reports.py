"""Exportación a Excel y copias de seguridad."""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from database.models import Event, EventStatus
from database.session import backup_path, db_path

ROLE_ORDER = {"Ponente": 0, "Organizador": 1, "Invitado VIP": 2, "Asistente": 3}
STATUS_ORDER = {"Confirmado": 0, "Pendiente": 1, "Cancelado": 2}


def export_attendees_excel(session: Session, event: Event, out_path: str | Path) -> Path:
    """Genera un .xlsx con los asistentes del evento."""
    rows = []
    for a in sorted(event.attendances, key=lambda x: (ROLE_ORDER.get(x.role, 9), x.person.last_name)):
        p = a.person
        rows.append({
            "Nombre": p.first_name,
            "Apellidos": p.last_name,
            "Email": p.email,
            "Teléfono": p.phone,
            "Empresa": p.company,
            "Cargo": p.position,
            "Etiquetas": p.tags,
            "Rol": a.role,
            "Estado": a.status,
            "Check-in": "Sí" if a.checked_in else "No",
            "Hora check-in": a.checked_in_at.strftime("%d/%m/%Y %H:%M") if a.checked_in_at else "",
        })

    df = pd.DataFrame(rows, columns=[
        "Nombre", "Apellidos", "Email", "Teléfono", "Empresa", "Cargo",
        "Etiquetas", "Rol", "Estado", "Check-in", "Hora check-in",
    ])
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in event.title)[:60]
    final_path = out_path / f"asistentes_{safe_title}_{event.start_at:%Y%m%d}.xlsx"
    with pd.ExcelWriter(final_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Asistentes", index=False)
        ws = writer.sheets["Asistentes"]
        for col in ws.columns:
            width = max(len(str(c.value)) if c.value else 0 for c in col) + 2
            ws.column_dimensions[col[0].column_letter].width = min(width, 40)
    return final_path


def export_all_people_excel(session: Session, out_path: str | Path) -> Path:
    from database.models import Person
    from sqlalchemy import select

    people = session.scalars(select(Person).order_by(Person.last_name)).all()
    rows = [{
        "ID": p.id, "Nombre": p.first_name, "Apellidos": p.last_name,
        "Alias": p.alias, "Email": p.email,
        "Teléfono": p.phone, "Empresa": p.company, "Cargo": p.position,
        "Etiquetas": p.tags,
        "Nº eventos": len(p.attendances),
        "Registro": p.created_at.strftime("%d/%m/%Y"),
    } for p in people]
    df = pd.DataFrame(rows)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_path = out_path / f"directorio_personas_{datetime.now():%Y%m%d_%H%M}.xlsx"
    df.to_excel(final_path, index=False)
    return final_path


def create_backup() -> Path:
    """Copia de seguridad de la base de datos con marca de tiempo."""
    src = db_path()
    if not src.exists():
        raise FileNotFoundError("No existe la base de datos todavía.")
    dest_dir = backup_path()
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"eventos_backup_{datetime.now():%Y%m%d_%H%M%S}.db"
    shutil.copy2(src, dest)
    return dest


def list_backups() -> list[Path]:
    d = backup_path()
    if not d.exists():
        return []
    return sorted(d.glob("eventos_backup_*.db"), reverse=True)
