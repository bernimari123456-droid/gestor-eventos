"""Diálogos modales de la aplicación."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateTimeEdit, QDialog, QDialogButtonBox,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QSlider,
    QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
    QFileDialog,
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
        self.alias = QLineEdit(person.alias if person else "")
        self.alias.setPlaceholderText("Apodo o nombre corto (opcional)")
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
        form.addRow("Alias", self.alias)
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
            "alias": self.alias.text(),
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
                fresh = session.get(Person, self.person.id)
                err = ppl_ctrl.update_person(session, fresh, **self._fields())
                person = fresh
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

        alias_txt = f" ({person.alias})" if person.alias else ""
        info = QLabel(
            f"<b>{person.full_name}{alias_txt}</b><br>"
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
                session.refresh(person)
                for attr in ("first_name", "last_name", "alias", "email", "phone",
                             "company", "position", "tags", "notes"):
                    setattr(self.person, attr, getattr(person, attr))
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
                fresh = session.get(Event, self._event_obj.id)
                err = ev_ctrl.update_event(session, fresh, **self._fields())
                event = fresh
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

# ---------------------------------------------------------------------------
# Secciones multimedia (Agencia / Capacitación)
# ---------------------------------------------------------------------------

from controllers import media as media_ctrl
from database.models import MediaEntry


class MediaEntryDialog(QDialog):
    """Crear o editar una entrada multimedia."""

    def __init__(self, parent, section: str, entry: MediaEntry | None = None) -> None:
        super().__init__(parent)
        self.section = section
        self.entry = entry
        self._image_src = ""
        self._video_src = ""
        self.setWindowTitle("Editar entrada" if entry else "Nueva entrada")
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(10)
        self.title = QLineEdit(entry.title if entry else "")
        self.icon = QLineEdit(entry.icon if entry else "📄")
        self.icon.setMaximumWidth(80)
        self.icon.setPlaceholderText("📷")
        self.description = QPlainTextEdit(entry.description if entry else "")
        self.description.setFixedHeight(70)

        # Imagen
        self.image_label = QLabel()
        self.image_label.setFixedSize(180, 110)
        self.image_label.setStyleSheet(
            "border: 1px dashed #888; border-radius: 8px; color: #888;"
        )
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._set_image_placeholder()
        img_row = QHBoxLayout()
        self.image_path = QLineEdit()
        self.image_path.setReadOnly(True)
        self.image_path.setPlaceholderText("Sin imagen")
        btn_img = QPushButton("Examinar…")
        btn_img.clicked.connect(self._pick_image)
        btn_img_clear = QPushButton("Quitar")
        btn_img_clear.clicked.connect(self._clear_image)
        img_row.addWidget(self.image_path, 1)
        img_row.addWidget(btn_img)
        img_row.addWidget(btn_img_clear)

        # Vídeos (varios por entrada)
        self._video_items = []  # ("keep", nombre_guardado) | ("new", ruta_original)
        if entry and entry.video_file:
            for name in entry.video_file.split("|"):
                if name:
                    self._video_items.append(("keep", name))
        self._video_keep = "|".join(n for k, n in self._video_items if k == "keep")
        if entry and entry.image_file:
            p = media_ctrl.media_abs_path(entry.image_file)
            self.image_path.setText(p.name if p else entry.image_file)
            self._image_keep = entry.image_file
            self._show_image(p)
        else:
            self._image_keep = ""

        # Lista de vídeos
        self.video_list = QListWidget()
        self.video_list.setFixedHeight(90)
        self._refresh_video_list()
        vid_btns = QHBoxLayout()
        btn_vid = QPushButton("＋ Añadir vídeo…")
        btn_vid.clicked.connect(self._pick_video)
        btn_vid_del = QPushButton("🗑 Quitar")
        btn_vid_del.clicked.connect(self._remove_video)
        vid_btns.addWidget(btn_vid)
        vid_btns.addWidget(btn_vid_del)
        vid_btns.addStretch(1)
        vid_widget = QWidget()
        vid_vbox = QVBoxLayout(vid_widget)
        vid_vbox.setContentsMargins(0, 0, 0, 0)
        vid_vbox.setSpacing(4)
        vid_vbox.addWidget(self.video_list)
        vid_vbox.addLayout(vid_btns)

        icon_row = QHBoxLayout()
        icon_row.addWidget(self.icon)
        icon_row.addWidget(QLabel("(emoji o símbolo)"))
        icon_row.addStretch(1)

        # Enlace externo
        self.link = QLineEdit(entry.link if entry else "")
        self.link.setPlaceholderText("https://… (opcional)")

        form.addRow("Título *", self.title)
        form.addRow("Icono", icon_row)
        form.addRow("Descripción", self.description)
        form.addRow("Imagen", img_row)
        form.addRow("", self.image_label)
        form.addRow("Vídeos", vid_widget)
        form.addRow("Enlace", self.link)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _set_image_placeholder(self) -> None:
        self.image_label.setText("Sin imagen")
        self.image_label.setPixmap(QPixmap())

    def _show_image(self, path) -> None:
        if path and Path(path).exists() and Path(path).suffix.lower() in media_ctrl.IMAGE_EXTS:
            pm = QPixmap(str(path)).scaled(
                176, 106, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.image_label.setPixmap(pm)
            self.image_label.setText("")
        else:
            self._set_image_placeholder()

    def _set_image(self, src: str) -> None:
        self._image_src = src
        if src:
            self.image_path.setText(Path(src).name)
            self._show_image(src)
        else:
            self.image_path.setText("")
            self._set_image_placeholder()

    def _clear_image(self) -> None:
        self._image_keep = ""
        self._set_image("")

    def _refresh_video_list(self) -> None:
        self.video_list.clear()
        for idx, (kind, val) in enumerate(self._video_items):
            name = Path(val).name
            text = f"{name}  (nuevo)" if kind == "new" else name
            it = QListWidgetItem(text, self.video_list)
            it.setData(Qt.ItemDataRole.UserRole, idx)

    def _pick_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Elegir imagen", "",
            "Imágenes (*.png *.jpg *.jpeg *.bmp *.gif *.webp)",
        )
        if path:
            self._set_image(path)

    def _pick_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Elegir vídeo", "",
            "Vídeos (*.mp4 *.avi *.mkv *.mov *.wmv *.webm *.m4v)",
        )
        if path:
            self._video_items.append(("new", path))
            self._refresh_video_list()

    def _remove_video(self) -> None:
        row = self.video_list.currentRow()
        if 0 <= row < len(self._video_items):
            del self._video_items[row]
            self._refresh_video_list()

    def _resolve_media(self, src: str, keep: str) -> str:
        """Devuelve el nombre de archivo a guardar: importa el nuevo o conserva el anterior."""
        if src:
            stored = media_ctrl.import_media_file(src)
            if stored:
                return stored
        return keep

    def _on_save(self) -> None:
        session = _session()
        try:
            image_file = self._resolve_media(self._image_src, getattr(self, "_image_keep", ""))
            # Resolver lista de vídeos (varios separados por |)
            old_keep = set(filter(None, self._video_keep.split("|")))
            video_names = []
            for kind, val in self._video_items:
                if kind == "keep":
                    video_names.append(val)
                else:
                    stored = media_ctrl.import_media_file(val)
                    if stored:
                        video_names.append(stored)
            video_file = "|".join(video_names)
            # Borrar del disco los vídeos quitados de la lista
            for name in old_keep - set(video_names):
                p = media_ctrl.media_abs_path(name)
                if p:
                    try:
                        p.unlink()
                    except OSError:
                        pass
            if self.entry:
                fresh = session.get(MediaEntry, self.entry.id)
                err = media_ctrl.update_entry(
                    session, fresh, self.title.text(), self.description.toPlainText(),
                    self.icon.text(), image_file, video_file, self.link.text(),
                    fresh.phone, fresh.email, fresh.ref_id,
                )
            else:
                _, err = media_ctrl.create_entry(
                    session, self.section, self.title.text(), self.description.toPlainText(),
                    self.icon.text(), image_file, video_file, self.link.text(),
                )
            if err:
                QMessageBox.warning(self, "Datos inválidos", err)
                return
            self.accept()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error al guardar", str(exc))
        finally:
            session.close()


class MediaViewerDialog(QDialog):
    """Visor de una entrada multimedia: imagen/vídeo reproducible + enlace."""

    def __init__(self, parent, entry: MediaEntry, on_changed=None) -> None:
        super().__init__(parent)
        self.entry = entry
        self.on_changed = on_changed
        self.setWindowTitle(entry.title)
        self.resize(720, 580)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Cabecera con icono
        head = QLabel(f"<span style='font-size:22px'>{entry.icon}</span>&nbsp;&nbsp;"
                      f"<b style='font-size:16px'>{entry.title}</b>")
        head.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(head)

        img_path = media_ctrl.media_abs_path(entry.image_file)
        vid_paths = []
        for n in (entry.video_file or "").split("|"):
            p = media_ctrl.media_abs_path(n)
            if p:
                vid_paths.append(p)
        has_video = bool(vid_paths)

        # Imagen grande o icono (portada cuando hay vídeo)
        self.media_label = QLabel()
        self.media_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.media_label.setMinimumHeight(280)
        self.media_label.setStyleSheet("border-radius: 10px;")
        layout.addWidget(self.media_label, 1)

        if img_path:
            self._show_big_image(img_path, entry.icon)
        else:
            self.media_label.setText(f"<span style='font-size:64px'>{entry.icon}</span>")
            self.media_label.setTextFormat(Qt.TextFormat.RichText)

        # Reproductor de vídeo integrado
        self.video_box = QWidget()
        self.video_box.setVisible(False)
        vbox = QVBoxLayout(self.video_box)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(8)
        layout.addWidget(self.video_box, 1)

        if has_video:
            self._setup_video(vid_paths)
            if img_path:
                # Con imagen de muestra: mostrarla hasta pulsar reproducir
                self.video_box.setVisible(False)
                self.media_label.setVisible(True)
            else:
                self.media_label.setVisible(False)
                self.video_box.setVisible(True)

        self.play_overlay_btn = None
        if has_video and img_path:
            n = len(vid_paths)
            self.play_overlay_btn = QPushButton(
                f"▶  Reproducir vídeo" + (f" ({n})" if n > 1 else ""))
            self.play_overlay_btn.setObjectName("primary")
            self.play_overlay_btn.setFixedHeight(38)
            self.play_overlay_btn.clicked.connect(self._start_video)
            layout.addWidget(self.play_overlay_btn)

        if entry.description:
            desc = QLabel(entry.description)
            desc.setWordWrap(True)
            desc.setObjectName("muted")
            layout.addWidget(desc)

        # Botones de acción
        row = QHBoxLayout()
        if has_video:
            btn_ext = QPushButton("↗ Abrir en app externa")
            btn_ext.clicked.connect(
                lambda: os.startfile(str(self._current_video())))  # noqa: S606
            row.addWidget(btn_ext)
        if entry.link:
            btn_link = QPushButton("🔗 Abrir enlace")
            btn_link.clicked.connect(
                lambda: QDesktopServices.openUrl(QUrl(entry.link))
            )
            row.addWidget(btn_link)

        btn_edit = QPushButton("✎ Editar")
        btn_edit.clicked.connect(self._edit)
        btn_delete = QPushButton("🗑 Eliminar")
        btn_delete.setObjectName("danger")
        btn_delete.clicked.connect(self._delete)
        btn_close = QPushButton("Cerrar")
        btn_close.clicked.connect(self.accept)
        row.addStretch(1)
        row.addWidget(btn_edit)
        row.addWidget(btn_delete)
        row.addWidget(btn_close)
        layout.addLayout(row)

    # -- Vídeo ---------------------------------------------------------------
    def _current_video(self):
        idx = self.vid_combo.currentIndex() if hasattr(self, "vid_combo") else 0
        return self._vid_paths[max(0, min(idx, len(self._vid_paths) - 1))]

    def _setup_video(self, vid_paths) -> None:
        self._vid_paths = list(vid_paths)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.video = QVideoWidget(self)
        self.video.setMinimumHeight(300)
        self.player.setVideoOutput(self.video)
        self.player.setSource(QUrl.fromLocalFile(str(vid_paths[0])))

        vbox = self.video_box.layout()
        # Selector si hay varios vídeos
        if len(vid_paths) > 1:
            self.vid_combo = QComboBox()
            for i, p in enumerate(vid_paths, 1):
                self.vid_combo.addItem(f"Vídeo {i} — {p.name}", i - 1)
            self.vid_combo.currentIndexChanged.connect(self._switch_video)
            vbox.addWidget(self.vid_combo)
        vbox.addWidget(self.video, 1)

        ctrl = QHBoxLayout()
        ctrl.setSpacing(10)
        self.play_btn = QPushButton("▶")
        self.play_btn.setFixedWidth(42)
        self.play_btn.clicked.connect(self._toggle_play)
        ctrl.addWidget(self.play_btn)
        if len(vid_paths) > 1:
            self.prev_btn = QPushButton("⏮")
            self.prev_btn.setFixedWidth(42)
            self.prev_btn.setToolTip("Vídeo anterior")
            self.prev_btn.clicked.connect(lambda: self._step_video(-1))
            self.next_btn = QPushButton("⏭")
            self.next_btn.setFixedWidth(42)
            self.next_btn.setToolTip("Siguiente vídeo")
            self.next_btn.clicked.connect(lambda: self._step_video(1))
            ctrl.addWidget(self.prev_btn)
            ctrl.addWidget(self.next_btn)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.sliderMoved.connect(self.player.setPosition)
        self.time_label = QLabel("0:00 / 0:00")
        self.time_label.setObjectName("muted")
        ctrl.addWidget(self.slider, 1)
        ctrl.addWidget(self.time_label)
        vbox.addLayout(ctrl)

        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        vbox.addWidget(self.status_label)

        self.player.positionChanged.connect(self._on_position)
        self.player.durationChanged.connect(self._on_duration)
        self.player.playbackStateChanged.connect(self._on_state)
        self.player.mediaStatusChanged.connect(self._on_status)

    def _step_video(self, delta: int) -> None:
        """Salta al vídeo anterior/siguiente sin esperar a que termine."""
        n = len(self._vid_paths)
        if n < 2:
            return
        cur = self.vid_combo.currentIndex() if hasattr(self, "vid_combo") else 0
        self.vid_combo.setCurrentIndex((cur + delta) % n)

    def _switch_video(self, idx: int) -> None:
        if 0 <= idx < len(self._vid_paths):
            self.player.setSource(QUrl.fromLocalFile(str(self._vid_paths[idx])))
            if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                self.player.play()

    def _start_video(self) -> None:
        self.media_label.setVisible(False)
        if self.play_overlay_btn:
            self.play_overlay_btn.setVisible(False)
        self.video_box.setVisible(True)
        self.player.play()

    def _toggle_play(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    @staticmethod
    def _fmt(ms: int) -> str:
        s = max(0, ms // 1000)
        return f"{s // 60}:{s % 60:02d}"

    def _on_position(self, ms: int) -> None:
        if not self.slider.isSliderDown():
            self.slider.setValue(ms)
        self.time_label.setText(f"{self._fmt(ms)} / {self._fmt(self.player.duration())}")

    def _on_duration(self, ms: int) -> None:
        self.slider.setRange(0, ms)

    def _on_state(self, state) -> None:
        self.play_btn.setText("⏸" if state == QMediaPlayer.PlaybackState.PlayingState else "▶")

    def _on_status(self, status) -> None:
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.player.setPosition(0)
            self.play_btn.setText("▶")
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            self.status_label.setText("⚠ No se pudo reproducir este formato de vídeo.")

    def _show_big_image(self, path, icon: str = "📄") -> None:
        pm = QPixmap(str(path))
        if not pm.isNull():
            self.media_label.setPixmap(pm.scaled(
                580, 360, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
        else:
            self.media_label.setText(f"<span style='font-size:64px'>{icon}</span>")
            self.media_label.setTextFormat(Qt.TextFormat.RichText)

    def _edit(self) -> None:
        dlg = MediaEntryDialog(self, self.entry.section, self.entry)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._changed()

    def _delete(self) -> None:
        if ask_confirm(self, "Eliminar entrada",
                       f"¿Eliminar «{self.entry.title}» y sus archivos multimedia?"):
            session = _session()
            try:
                media_ctrl.delete_entry(session, session.get(MediaEntry, self.entry.id))
            except Exception as exc:  # noqa: BLE001
                QMessageBox.critical(self, "Error al eliminar", str(exc))
                return
            finally:
                session.close()
            self._changed()

    def _changed(self) -> None:
        if self.on_changed:
            self.on_changed()
        self.accept()
