"""Página de gestión de Personas (directorio)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QHeaderView, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from controllers import people as ppl_ctrl
from database.models import Person
from database.session import get_session_factory
from ui.dialogs import PersonDialog, PersonProfileDialog, ask_confirm
from ui.widgets import PAGE_ACCENTS, Avatar, SectionHeader


class PeoplePage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.session = get_session_factory()()
        self._people: list[Person] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        accent = PAGE_ACCENTS["people"]
        title = SectionHeader("Directorio de personas", accent=accent)
        layout.addWidget(title)

        # Barra de búsqueda y filtros
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar por nombre, email, empresa, teléfono…")
        self.search.textChanged.connect(self.refresh)
        self.tag_filter = QComboBox()
        self.tag_filter.addItem("Todas las etiquetas", None)
        self.tag_filter.currentIndexChanged.connect(self.refresh)
        btn_new = QPushButton("＋ Nueva persona")
        btn_new.setObjectName("primary")
        btn_new.clicked.connect(self._new_person)
        btn_edit = QPushButton("✎ Editar")
        btn_edit.clicked.connect(self._edit_person)
        btn_delete = QPushButton("🗑 Eliminar")
        btn_delete.setObjectName("danger")
        btn_delete.clicked.connect(self._delete_person)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.tag_filter)
        bar.addWidget(btn_new)
        bar.addWidget(btn_edit)
        bar.addWidget(btn_delete)
        layout.addLayout(bar)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Nombre", "Apellidos", "Email", "Teléfono", "Empresa / Cargo", "Etiquetas"]
        )
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.itemDoubleClicked.connect(lambda _i: self._open_profile())
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        layout.addWidget(self.table, 1)

        self.refresh()

    def _reload_tags(self) -> None:
        current = self.tag_filter.currentData()
        self.tag_filter.blockSignals(True)
        self.tag_filter.clear()
        self.tag_filter.addItem("Todas las etiquetas", None)
        for tag in ppl_ctrl.list_tags(self.session):
            self.tag_filter.addItem(tag, tag)
        idx = self.tag_filter.findData(current)
        if idx >= 0:
            self.tag_filter.setCurrentIndex(idx)
        self.tag_filter.blockSignals(False)

    def refresh(self) -> None:
        self._people = ppl_ctrl.search_people(
            self.session, self.search.text(), self.tag_filter.currentData()
        )
        self.table.setRowCount(len(self._people))
        for row, p in enumerate(self._people):
            empresa = " / ".join(x for x in [p.company, p.position] if x) or "—"
            values = [
                p.first_name, p.last_name, p.email, p.phone or "—",
                empresa, p.tags or "—",
            ]
            for col, val in enumerate(values):
                if col == 0:
                    self.table.setCellWidget(row, col, Avatar(p.full_name, p.first_name))
                    continue
                item = QTableWidgetItem(val)
                item.setData(Qt.ItemDataRole.UserRole, p.id)
                self.table.setItem(row, col, item)
        self._reload_tags()

    def _selected_person(self) -> Person | None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._people):
            return None
        return self._people[row]

    def _new_person(self) -> None:
        dlg = PersonDialog(self)
        if dlg.exec() == PersonDialog.DialogCode.Accepted:
            self.refresh()

    def _edit_person(self) -> None:
        p = self._selected_person()
        if not p:
            QMessageBox.information(self, "Sin selección", "Selecciona una persona de la lista.")
            return
        dlg = PersonDialog(self, p)
        if dlg.exec() == PersonDialog.DialogCode.Accepted:
            self.refresh()

    def _delete_person(self) -> None:
        p = self._selected_person()
        if not p:
            return
        if not ask_confirm(
            self, "Eliminar persona",
            f"¿Eliminar a {p.full_name}? Se eliminarán también sus registros de asistencia.",
        ):
            return
        ppl_ctrl.delete_person(self.session, p)
        self.refresh()

    def _open_profile(self) -> None:
        p = self._selected_person()
        if p:
            dlg = PersonProfileDialog(self, p)
            dlg.exec()
            self.refresh()
