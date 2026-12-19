"""Diálogos modales de la aplicación."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateTimeEdit, QDialog, QDialogButtonBox,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPlainTextEdit, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from controllers import attendance as att_ctrl
from controllers import events as ev_ctrl
from controllers import people as ppl_ctrl
from database.models import (
    Attendance, AttendanceRole, AttendanceStatus, Event, EventStatus, Person,
)
from database.session import get_session_factory
from ui.widgets import CapacityBar


def _session():
    return get_session_factory()()


def ask_confirm(parent: QWidget, title: str, text: str) -> bool:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(title)
    box.setText(text)
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    box.setDefaultButton(QMessageBox.StandardButton.No)
    return box.exec() == QMessageBox.StandardButton.Yes


# ---------------------------------------------------------------------------
# Persona
# ---------------------------------------------------------------------------

class PersonDialog(QDialog):
    """Crear o editar una persona."""

    def __init__(self, parent=None, person: Person | None = None) -> None:
        super().__init__(parent)
        self.person = person
        self.setWindowTitle("Editar persona" if person else "Nueva persona")
        self.setMinimumWidth(460)

        form = QFormLayout(self)
        form.setSpacing(10)
        form.setContentsMargins(20, 20, 20, 20)

        self.first_name = QLineEdit(person.first_name if person else "")
        self.last_name = QLineEdit(person.last_name if person else "")
        self.email = QLineEdit(person.email if person else "")
        self.phone = QLineEdit(person.phone if person else "")
        self.company = QLineEdit(person.company if person else "")
        self.position = QLineEdit(person.position if person else "")
        self.tags = QLineEdit(person.tags if person else "")
        self.tags.setPlaceholderText("Separadas por comas: VIP, Ponente, Cliente…")
        self.notes = QPlainTextEdit(person.notes if person else "")
        self.notes.setPlaceholderText("Notas internas…")
        self.notes.setFixedHeight(80)

        form.addRow("Nombre *", self.first_name)
        form.addRow("Apellidos", self.last_name)
        form.addRow("Email *", self.email)
        form.addRow("Teléfono", self.phone)
        form.addRow("Empresa", self.company)
        form.addRow("Cargo", self.position)
        form.addRow("Etiquetas", self.tags)
        form.addRow("Notas", self.notes)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _fields(self) -> dict:
        return {
            "first_name": self.first_name.text(),
            "last_name": self.last_name.text(),
            "email": self.email.text(),
            "phone": self.phone.text(),
            "company": self.company.text(),
            "position": self.position.text(),
            "tags": self.tags.text(),
            "notes": self.notes.toPlainText(),
        }

    def _on_save(self) -> None:
        session = _session()
        try:
            if self.person:
                err = ppl_ctrl.update_person(session, self.person, **self._fields())
                person = self.person
            else:
                person, err = ppl_ctrl.create_person(session, **self._fields())
            if err:
                QMessageBox.warning(self, "Datos inválidos", err)
                return
            self.person = person
            self.accept()
        finally:
            session.close()


class PersonProfileDialog(QDialog):
    """Ficha de perfil con historial de eventos."""

    def __init__(self, parent, person: Person) -> None:
        super().__init__(parent)
        self.person = person
        self.setWindowTitle(f"Perfil — {person.full_name}")
        self.resize(720, 480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        info = QLabel(
            f"<b>{person.full_name}</b><br>"
            f"{person.email} · {person.phone or 'sin teléfono'}<br>"
            f"{person.company or '—'} · {person.position or '—'}<br>"
            f"Etiquetas: {person.tags or '—'}"
        )
        info.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(info)

        hist_label = QLabel("Historial de eventos")
        hist_label.setObjectName("sectionTitle")
        layout.addWidget(hist_label)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Evento", "Fecha", "Rol", "Estado", "Check-in"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        edit_btn = QPushButton("Editar persona")
        edit_btn.clicked.connect(self._edit_person)
        close_btn = QPushButton("Cerrar")
        close_btn.clicked.connect(self.accept)
        buttons.addWidget(edit_btn)
        buttons.addStretch(1)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)

        self._reload()

    def _reload(self) -> None:
        session = _session()
        try:
            history = ppl_ctrl.person_history(session, self.person.id)
        finally:
            session.close()
        self.table.setRowCount(len(history))
        for row, att in enumerate(history):
            e: Event = att.event
            self.table.setItem(row, 0, QTableWidgetItem(e.title))
            self.table.setItem(row, 1, QTableWidgetItem(e.start_at.strftime("%d/%m/%Y %H:%M")))
            self.table.setItem(row, 2, QTableWidgetItem(att.role))
            self.table.setItem(row, 3, QTableWidgetItem(att.status))
            self.table.setItem(row, 4, QTableWidgetItem("Sí" if att.checked_in else "—"))

    def _edit_person(self) -> None:
        session = _session()
        try:
            person = session.get(Person, self.person.id)
            dlg = PersonDialog(self, person)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                session.refresh(self.person)
                self.setWindowTitle(f"Perfil — {self.person.full_name}")
                self._reload()
        finally:
            session.close()


# ---------------------------------------------------------------------------
# Evento
# ---------------------------------------------------------------------------

class EventDialog(QDialog):
    """Crear o editar un evento."""

    def __init__(self, parent=None, event: Event | None = None) -> None:
        super().__init__(parent)
        self._event_obj = event  # no usar self.event: colisiona con QObject.event()
        self.setWindowTitle("Editar evento" if event else "Nuevo evento")
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(10)
        self.title = QLineEdit(event.title if event else "")
        self.description = QPlainTextEdit(event.description if event else "")
        self.description.setFixedHeight(70)
        self.start = QDateTimeEdit(
            event.start_at if event else datetime.now().replace(minute=0, second=0, microsecond=0)
        )
        self.start.setCalendarPopup(True)
        self.start.setDisplayFormat("dd/MM/yyyy HH:mm")
        self.end = QDateTimeEdit(
            event.end_at if event else (event.start_at if event else datetime.now())
        )
        self.end.setCalendarPopup(True)
        self.end.setDisplayFormat("dd/MM/yyyy HH:mm")
        self.location = QLineEdit(event.location if event else "")
        self.is_online = QCheckBox("Evento online (enlace)")
        self.is_online.setChecked(bool(event and event.is_online))
        self.capacity = QSpinBox()
        self.capacity.setRange(0, 100000)
        self.capacity.setSpecialValueText("Sin límite")
        self.capacity.setValue(event.max_capacity or 0 if event else 0)
        self.status = QComboBox()
        self.status.addItems(EventStatus.ALL)
        if event:
            self.status.setCurrentText(event.status)

        form.addRow("Título *", self.title)
        form.addRow("Descripción", self.description)
        form.addRow("Inicio *", self.start)
        form.addRow("Fin *", self.end)
        form.addRow("Ubicación / enlace", self.location)
        form.addRow("", self.is_online)
        form.addRow("Aforo máximo", self.capacity)
        form.addRow("Estado", self.status)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _fields(self) -> dict:
        return {
            "title": self.title.text(),
            "description": self.description.toPlainText(),
            "start_at": self.start.dateTime().toPython(),
            "end_at": self.end.dateTime().toPython(),
            "location": self.location.text(),
            "is_online": self.is_online.isChecked(),
            "max_capacity": self.capacity.value() or None,
            "status": self.status.currentText(),
        }

    def _on_save(self) -> None:
        session = _session()
        try:
            if self._event_obj:
                err = ev_ctrl.update_event(session, self._event_obj, **self._fields())
                event = self._event_obj
            else:
                event, err = ev_ctrl.create_event(session, **self._fields())
            if err:
                QMessageBox.warning(self, "Datos inválidos", err)
                return
            self._event_obj = event
            self.accept()
        finally:
            session.close()


class AttendanceDialog(QDialog):
    """Añadir una persona a un evento (existente o nueva al vuelo)."""

    def __init__(self, parent, event: Event) -> None:
        super().__init__(parent)
        self._event_obj = event  # no usar self.event: colisiona con QObject.event()
        self.setWindowTitle(f"Añadir asistente — {event.title}")
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        self.person_combo = QComboBox()
        session = _session()
        try:
            people = ppl_ctrl.search_people(session)
        finally:
            session.close()
        self._people_by_id = {p.id: p for p in people}
        self.person_combo.addItem("— Seleccionar persona existente —", None)
        for p in people:
            self.person_combo.addItem(f"{p.full_name} ({p.email})", p.id)
        self.person_combo.currentIndexChanged.connect(self._toggle_new_person)
        layout.addWidget(QLabel("Persona"))
        layout.addWidget(self.person_combo)

        # Alta rápida de persona nueva
        self.new_box = QWidget()
        form = QFormLayout(self.new_box)
        form.setContentsMargins(0, 0, 0, 0)
        self.new_first = QLineEdit()
        self.new_last = QLineEdit()
        self.new_email = QLineEdit()
        form.addRow("Nombre *", self.new_first)
        form.addRow("Apellidos", self.new_last)
        form.addRow("Email *", self.new_email)
        layout.addWidget(self.new_box)
        self.new_box.setVisible(False)

        self.role = QComboBox()
        self.role.addItems(AttendanceRole.ALL)
        self.status = QComboBox()
        self.status.addItems(AttendanceStatus.ALL)
        form2 = QFormLayout()
        form2.addRow("Rol", self.role)
        form2.addRow("Estado", self.status)
        layout.addLayout(form2)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Añadir")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._toggle_new_person()

    def _toggle_new_person(self, _idx: int = 0) -> None:
        self.new_box.setVisible(self.person_combo.currentData() is None)

    def _on_save(self) -> None:
        session = _session()
        try:
            event = session.get(Event, self._event_obj.id)
            person_id = self.person_combo.currentData()
            if person_id is None:
                person, err = att_ctrl.quick_create_person(
                    session, self.new_first.text(), self.new_last.text(), self.new_email.text()
                )
                if err:
                    QMessageBox.warning(self, "No se pudo crear la persona", err)
                    return
            else:
                person = session.get(Person, person_id)

            _, err = att_ctrl.add_person_to_event(
                session, person, event,
                role=self.role.currentText(), status=self.status.currentText(),
            )
            if err:
                QMessageBox.warning(self, "No se pudo añadir", err)
                return
            self.accept()
        finally:
            session.close()


class EditAttendanceDialog(QDialog):
    """Editar rol y estado de un asistente."""

    def __init__(self, parent, att: Attendance) -> None:
        super().__init__(parent)
        self.att = att
        self.setWindowTitle("Editar asistente")
        self.setMinimumWidth(320)

        form = QFormLayout(self)
        form.setContentsMargins(20, 20, 20, 20)
        self.role = QComboBox()
        self.role.addItems(AttendanceRole.ALL)
        self.role.setCurrentText(att.role)
        self.status = QComboBox()
        self.status.addItems(AttendanceStatus.ALL)
        self.status.setCurrentText(att.status)
        form.addRow("Rol", self.role)
        form.addRow("Estado", self.status)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _on_save(self) -> None:
        session = _session()
        try:
            att = session.get(Attendance, self.att.id)
            err = att_ctrl.update_attendance(session, att, self.role.currentText(), self.status.currentText())
            if err:
                QMessageBox.warning(self, "Error", err)
                return
            self.accept()
        finally:
            session.close()


# ---------------------------------------------------------------------------
# Detalle de evento (asistentes + check-in + exportación)
# ---------------------------------------------------------------------------

class EventDetailDialog(QDialog):
    """Gestión completa de un evento: asistentes, roles, check-in y Excel."""

    def __init__(self, parent, event: Event) -> None:
        super().__init__(parent)
        self.event_id = event.id
        self.setWindowTitle(f"Evento — {event.title}")
        self.resize(860, 560)
        self.checkin_mode = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)

        session = _session()
        try:
            ev = ev_ctrl.get_event(session, event.id)
            self._render_header(ev)
        finally:
            session.close()

        # --- Cabecera ---
        self.header = QLabel()
        self.header.setTextFormat(Qt.TextFormat.RichText)
        self.header.setWordWrap(True)
        layout.addWidget(self.header)

        self.capacity_bar = CapacityBar()
        layout.addWidget(self.capacity_bar)

        # --- Barra de herramientas ---
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("＋ Añadir asistente")
        self.add_btn.setObjectName("primary")
        self.add_btn.clicked.connect(self._add_attendee)
        self.edit_btn = QPushButton("✎ Editar asistente")
        self.edit_btn.clicked.connect(self._edit_attendee)
        self.remove_btn = QPushButton("🗑 Quitar")
        self.remove_btn.setObjectName("danger")
        self.remove_btn.clicked.connect(self._remove_attendee)
        self.checkin_btn = QPushButton("✔ Check-in")
        self.checkin_btn.setCheckable(True)
        self.checkin_btn.toggled.connect(self._toggle_checkin_mode)
        self.export_btn = QPushButton("⬇ Exportar Excel")
        self.export_btn.clicked.connect(self._export_excel)
        self.edit_event_btn = QPushButton("✎ Editar evento")
        self.edit_event_btn.clicked.connect(self._edit_event)
        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.remove_btn)
        toolbar.addStretch(1)
        toolbar.addWidget(self.checkin_btn)
        toolbar.addWidget(self.export_btn)
        toolbar.addWidget(self.edit_event_btn)
        layout.addLayout(toolbar)

        # --- Tabla de asistentes ---
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Nombre", "Email", "Rol", "Estado", "Check-in", "Hora"]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.itemDoubleClicked.connect(self._on_row_double_click)
        layout.addWidget(self.table, 1)

        self.hint = QLabel("")
        self.hint.setObjectName("muted")
        layout.addWidget(self.hint)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        close_btn = QPushButton("Cerrar")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        layout.addLayout(bottom)

        self._reload()

    # -- helpers ---------------------------------------------------------
    def _render_header(self, ev: Event) -> None:
        loc = "Enlace online" if ev.is_online else (ev.location or "—")
        status_color = {"Publicado": "#4cc2ff", "En curso": "#6ccb5f",
                         "Finalizado": "#9d9d9d", "Cancelado": "#e81123"}.get(ev.status, "#9d9d9d")
        self.header.setText(
            f"<span style='font-size:16px;font-weight:600'>{ev.title}</span>"
            f" &nbsp; <span style='color:{status_color};font-weight:600'>{ev.status}</span><br>"
            f"{ev.start_at:%d/%m/%Y %H:%M} → {ev.end_at:%d/%m/%Y %H:%M} &nbsp;·&nbsp; {loc}"
        )
        self._event_title = ev.title

    def _reload(self) -> None:
        session = _session()
        try:
            ev = ev_ctrl.get_event(session, self.event_id)
            self._render_header(ev)
            self.capacity_bar.set_values(ev.confirmed_count, ev.max_capacity)
            attendees = att_ctrl.list_attendees(session, self.event_id)
            self.table.setRowCount(len(attendees))
            for row, a in enumerate(attendees):
                p = a.person
                vals = [
                    p.full_name, p.email, a.role, a.status,
                    "✔" if a.checked_in else "—",
                    a.checked_in_at.strftime("%H:%M") if a.checked_in_at else "",
                ]
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    item.setData(Qt.ItemDataRole.UserRole, a.id)
                    self.table.setItem(row, col, item)
        finally:
            session.close()
        self._update_hint()

    def _update_hint(self) -> None:
        if self.checkin_mode:
            self.hint.setText("Modo check-in activado: haz doble clic en una fila para marcar/desmarcar asistencia real.")
        else:
            self.hint.setText("")

    def _selected_attendance_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    # -- acciones ----------------------------------------------------------
    def _add_attendee(self) -> None:
        session = _session()
        try:
            ev = session.get(Event, self.event_id)
            dlg = AttendanceDialog(self, ev)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self._reload()
        finally:
            session.close()

    def _edit_attendee(self) -> None:
        aid = self._selected_attendance_id()
        if aid is None:
            QMessageBox.information(self, "Sin selección", "Selecciona un asistente de la lista.")
            return
        session = _session()
        try:
            att = session.get(Attendance, aid)
            dlg = EditAttendanceDialog(self, att)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self._reload()
        finally:
            session.close()

    def _remove_attendee(self) -> None:
        aid = self._selected_attendance_id()
        if aid is None:
            return
        if not ask_confirm(self, "Quitar asistente", "¿Eliminar a esta persona del evento?"):
            return
        session = _session()
        try:
            att = session.get(Attendance, aid)
            att_ctrl.remove_attendee(session, att)
            self._reload()
        finally:
            session.close()

    def _toggle_checkin_mode(self, checked: bool) -> None:
        self.checkin_mode = checked
        self.checkin_btn.setText("✔ Check-in: ON" if checked else "✔ Check-in")
        self._update_hint()

    def _on_row_double_click(self, item: QTableWidgetItem) -> None:
        if not self.checkin_mode:
            return
        aid = item.data(Qt.ItemDataRole.UserRole)
        session = _session()
        try:
            att = session.get(Attendance, aid)
            att_ctrl.toggle_check_in(session, att)
            self._reload()
        finally:
            session.close()

    def _export_excel(self) -> None:
        from controllers import reports
        session = _session()
        try:
            ev = ev_ctrl.get_event(session, self.event_id)
            path = reports.export_attendees_excel(session, ev, "exports")
            QMessageBox.information(
                self, "Exportación completada",
                f"Lista de asistentes exportada a:\n{path}",
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error al exportar", str(exc))
        finally:
            session.close()

    def _edit_event(self) -> None:
        session = _session()
        try:
            ev = session.get(Event, self.event_id)
            dlg = EventDialog(self, ev)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self._reload()
        finally:
            session.close()
