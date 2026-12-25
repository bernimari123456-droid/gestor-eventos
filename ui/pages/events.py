"""Página de gestión de Eventos."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QHBoxLayout, QHeaderView, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from controllers import events as ev_ctrl
from database.models import Event
from database.session import get_session_factory
from ui.dialogs import EventDetailDialog, EventDialog, ask_confirm
from ui.widgets import PAGE_ACCENTS, CapacityBar, SectionHeader

STATUS_COLORS = {
    "Borrador": "#8a8a8a", "Publicado": "#1a73e8", "En curso": "#188038",
    "Finalizado": "#5f6368", "Cancelado": "#d93025",
}


class EventsPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.session = get_session_factory()()
        self._events: list[Event] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        accent = PAGE_ACCENTS["events"]
        title = SectionHeader("Eventos", accent=accent)
        layout.addWidget(title)

        bar = QHBoxLayout()
        btn_new = QPushButton("＋ Nuevo evento")
        btn_new.setObjectName("primary")
        btn_new.clicked.connect(self._new_event)
        btn_edit = QPushButton("✎ Editar")
        btn_edit.clicked.connect(self._edit_event)
        btn_manage = QPushButton("👥 Gestionar asistentes")
        btn_manage.clicked.connect(self._manage_event)
        btn_delete = QPushButton("🗑 Eliminar")
        btn_delete.setObjectName("danger")
        btn_delete.clicked.connect(self._delete_event)
        bar.addWidget(btn_new)
        bar.addStretch(1)
        bar.addWidget(btn_edit)
        bar.addWidget(btn_manage)
        bar.addWidget(btn_delete)
        layout.addLayout(bar)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Título", "Inicio", "Fin", "Ubicación", "Estado", "Aforo", "Ocupación"]
        )
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        for col, width in enumerate([260, 130, 130, 210, 100, 70, 150]):
            self.table.setColumnWidth(col, width)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.itemDoubleClicked.connect(lambda _i: self._manage_event())
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table, 1)

        self.refresh()

    def refresh(self) -> None:
        self.session.expire_all()
        self._events = ev_ctrl.list_events(self.session)
        self.table.setRowCount(len(self._events))
        for row, e in enumerate(self._events):
            loc = "Enlace online" if e.is_online else (e.location or "—")
            values = [
                e.title,
                e.start_at.strftime("%d/%m/%Y %H:%M"),
                e.end_at.strftime("%d/%m/%Y %H:%M"),
                loc,
                e.status,
                str(e.max_capacity) if e.max_capacity else "∞",
            ]
            for col, val in enumerate(values):
                item = QTableWidgetItem(val)
                if col == 4:
                    item.setForeground(QColor(STATUS_COLORS.get(val, "#ffffff")))
                item.setData(Qt.ItemDataRole.UserRole, e.id)
                self.table.setItem(row, col, item)
            # Mini barra de ocupación en la última columna
            bar = CapacityBar()
            bar.set_values(e.confirmed_count, e.max_capacity)
            bar.setFixedHeight(30)
            self.table.setCellWidget(row, 6, bar)

    def _selected_event(self) -> Event | None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._events):
            return None
        return self._events[row]

    def _new_event(self) -> None:
        dlg = EventDialog(self)
        if dlg.exec() == EventDialog.DialogCode.Accepted:
            self.refresh()

    def _edit_event(self) -> None:
        e = self._selected_event()
        if not e:
            QMessageBox.information(self, "Sin selección", "Selecciona un evento de la lista.")
            return
        dlg = EventDialog(self, e)
        if dlg.exec() == EventDialog.DialogCode.Accepted:
            self.refresh()

    def _manage_event(self) -> None:
        e = self._selected_event()
        if not e:
            return
        dlg = EventDetailDialog(self, e)
        dlg.exec()
        self.refresh()

    def _delete_event(self) -> None:
        e = self._selected_event()
        if not e:
            return
        if not ask_confirm(
            self, "Eliminar evento",
            f"¿Eliminar el evento «{e.title}»? Se eliminarán también sus registros de asistencia.",
        ):
            return
        ev_ctrl.delete_event(self.session, e)
        self.refresh()
