"""Página de inicio: resumen y eventos de la semana."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QListWidget, QListWidgetItem, QVBoxLayout, QWidget,
)

from controllers import events as ev_ctrl
from controllers import people as ppl_ctrl
from database.models import Event, EventStatus
from database.session import get_session_factory
from ui.dialogs import EventDetailDialog
from ui.widgets import PAGE_ACCENTS, SectionHeader, StatCard


class DashboardPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.session = get_session_factory()()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        accent = PAGE_ACCENTS["dashboard"]
        title = SectionHeader("Panel de control", accent=accent)
        layout.addWidget(title)

        # Tarjetas de resumen
        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.card_people = StatCard("Personas registradas", "👥", accent=PAGE_ACCENTS["people"])
        self.card_events = StatCard("Próximos eventos", "📅", accent=PAGE_ACCENTS["events"])
        self.card_rate = StatCard("Tasa media de asistencia", "✔", accent=PAGE_ACCENTS["tools"])
        for c in (self.card_people, self.card_events, self.card_rate):
            cards.addWidget(c)
        layout.addLayout(cards)

        # Eventos de esta semana
        header = SectionHeader("Eventos de esta semana", accent=accent)
        layout.addWidget(header)
        self.week_list = QListWidget()
        self.week_list.itemDoubleClicked.connect(self._open_event)
        layout.addWidget(self.week_list, 1)

        self.refresh()

    def refresh(self) -> None:
        self.session.expire_all()
        ppl_count = ppl_ctrl.count_people(self.session)
        upcoming = ev_ctrl.count_upcoming(self.session)
        rate = ev_ctrl.average_attendance_rate(self.session)
        self.card_people.set_value(ppl_count)
        self.card_events.set_value(upcoming)
        self.card_rate.set_value(f"{rate:.0f}%")

        self.week_list.clear()
        for e in ev_ctrl.upcoming_events(self.session, days=7):
            item = QListWidgetItem(
                f"{e.start_at:%a %d/%m %H:%M}  —  {e.title}  "
                f"({e.confirmed_count}{'/' + str(e.max_capacity) if e.max_capacity else ''} · {e.status})"
            )
            item.setData(Qt.ItemDataRole.UserRole, e.id)
            self.week_list.addItem(item)
        if self.week_list.count() == 0:
            item = QListWidgetItem("No hay eventos en los próximos 7 días.")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.week_list.addItem(item)

    def _open_event(self, item: QListWidgetItem) -> None:
        eid = item.data(Qt.ItemDataRole.UserRole)
        if eid is None:
            return
        ev = ev_ctrl.get_event(self.session, eid)
        if ev:
            dlg = EventDetailDialog(self, ev)
            dlg.exec()
            self.refresh()
