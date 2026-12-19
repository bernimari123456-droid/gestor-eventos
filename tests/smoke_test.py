"""Prueba de humo: ejercita controladores y la UI sin mostrar ventana (offscreen)."""
from __future__ import annotations

import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> None:
    from PySide6.QtWidgets import QApplication

    from controllers import attendance as att
    from controllers import events as ev
    from controllers import people as ppl
    from controllers import reports
    from database.models import Attendance, AttendanceRole, AttendanceStatus, Event, Person
    from database.seed import seed_if_empty
    from database.session import get_session_factory, init_db

    init_db()
    seed_if_empty()

    session = get_session_factory()()

    # --- CRUD personas ---
    person, err = ppl.create_person(
        session, first_name="Test", last_name="Smoke", email="test.smoke@ejemplo.com",
        phone="600000000", company="QA", position="Tester", tags="VIP", notes="prueba",
    )
    assert err is None and person is not None, err
    err = ppl.update_person(session, person, first_name="Test", last_name="Smoke",
                            email="test.smoke@ejemplo.com", phone="", company="QA",
                            position="Tester", tags="VIP, Staff", notes="")
    assert err is None, err
    people = ppl.search_people(session, "smoke")
    assert len(people) == 1
    assert ppl.search_people(session, tag="Staff")

    # --- CRUD eventos ---
    start = datetime.now() + timedelta(days=1)
    event, err = ev.create_event(
        session, title="Evento de prueba", description="desc",
        start_at=start, end_at=start + timedelta(hours=2),
        location="Sala A", is_online=False, max_capacity=10,
        status="Publicado",
    )
    assert err is None and event is not None, err
    err = ev.update_event(session, event, title="Evento de prueba 2",
                          description="desc", start_at=start,
                          end_at=start + timedelta(hours=2), location="Sala A",
                          is_online=False, max_capacity=10, status="En curso")
    assert err is None, err
    assert event in ev.list_events(session)

    # --- Asistencia ---
    a, err = att.add_person_to_event(session, person, event,
                                     role=AttendanceRole.SPEAKER,
                                     status=AttendanceStatus.CONFIRMED)
    assert err is None and a is not None, err
    assert att.add_person_to_event(session, person, event)[1] is not None  # duplicado
    assert att.update_attendance(session, a, AttendanceRole.ATTENDEE,
                                 AttendanceStatus.CONFIRMED) is None
    assert att.toggle_check_in(session, a) is True
    assert att.toggle_check_in(session, a) is False

    # --- Exportaciones ---
    with tempfile.TemporaryDirectory() as tmp:
        xlsx = reports.export_attendees_excel(session, event, tmp)
        assert xlsx.exists() and xlsx.stat().st_size > 0
        people_xlsx = reports.export_all_people_excel(session, tmp)
        assert people_xlsx.exists()

    backup = reports.create_backup()
    assert backup.exists()

    # --- Limpieza de datos de prueba ---
    ppl.delete_person(session, person)
    ev.delete_event(session, event)

    # --- UI offscreen ---
    app = QApplication.instance() or QApplication(sys.argv)
    from ui.main_window import MainWindow
    from ui.theme import apply_theme
    apply_theme(app, "dark")
    win = MainWindow()
    win.show()
    app.processEvents()
    for key in win.section_keys():
        win._switch_key(key)
        app.processEvents()
    apply_theme(app, "light")
    win._toggle_theme()
    app.processEvents()

    session.close()
    print("SMOKE TEST OK")


if __name__ == "__main__":
    main()
