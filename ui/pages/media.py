"""Página genérica de sección multimedia (Agencia / Capacitación)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QScrollArea, QStackedWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from controllers import media as media_ctrl
from database.models import MediaEntry
from database.session import get_session_factory
from ui.dialogs import MediaEntryDialog, MediaViewerDialog
from ui.widgets import PAGE_ACCENTS, SectionHeader


class MediaCard(QFrame):
    """Tarjeta visual de una entrada multimedia."""

    def __init__(self, entry: MediaEntry, accent: str, on_open, parent=None) -> None:
        super().__init__(parent)
        self._entry = entry
        self._on_open = on_open
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(240, 300)
        self.setStyleSheet(
            "QFrame { background: rgba(128,128,128,15); border: 1px solid rgba(128,128,128,45);"
            " border-radius: 12px; }"
            "QFrame:hover { border: 1px solid " + accent + "; }"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Miniatura: imagen o icono grande
        thumb = QLabel()
        thumb.setFixedHeight(140)
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_path = media_ctrl.media_abs_path(entry.image_file)
        pm = QPixmap(str(img_path)) if img_path else QPixmap()
        if not pm.isNull():
            pm = pm.scaled(
                216, 140, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            thumb.setPixmap(pm)
            thumb.setStyleSheet("background: transparent; border-radius: 8px;")
        else:
            thumb.setText(f"<span style='font-size:52px'>{entry.icon}</span>")
            thumb.setTextFormat(Qt.TextFormat.RichText)
            thumb.setStyleSheet(
                f"background: {accent}18; border-radius: 8px;"
            )
        layout.addWidget(thumb)

        title = QLabel(entry.title)
        title.setStyleSheet("font-weight: 600; font-size: 14px;")
        title.setWordWrap(True)
        layout.addWidget(title)

        badges = QHBoxLayout()
        if media_ctrl.media_abs_path(entry.video_file):
            v = QLabel("🎬 vídeo")
            v.setStyleSheet("color: #4cc2ff; font-size: 11px;")
            badges.addWidget(v)
        if img_path:
            i = QLabel("🖼 imagen")
            i.setStyleSheet("color: #6ccb5f; font-size: 11px;")
            badges.addWidget(i)
        if entry.link:
            l = QLabel("🔗 enlace")
            l.setStyleSheet("color: #b388ff; font-size: 11px;")
            badges.addWidget(l)
        badges.addStretch(1)
        layout.addLayout(badges)

        desc = QLabel(entry.description or " ")
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        desc.setMaximumHeight(50)
        layout.addWidget(desc)
        layout.addStretch(1)

        # Que el clic llegue a la tarjeta aunque caiga sobre una etiqueta
        for child in self.findChildren(QWidget):
            child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def mousePressEvent(self, event) -> None:
        self._on_open(self._entry)
        super().mousePressEvent(event)


class MediaSectionPage(QWidget):
    """Sección con rejilla de tarjetas multimedia."""

    def __init__(self, section_key: str, section_title: str,
                 parent=None) -> None:
        super().__init__(parent)
        self.section_key = section_key
        self.section_title = section_title
        self.accent = PAGE_ACCENTS.get(section_key, "#4cc2ff")
        self.session = get_session_factory()()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        header = SectionHeader(section_title, accent=self.accent)
        header.add_widget(self._count_label())
        self.btn_view = QPushButton("☰ Vista tabla")
        self.btn_view.setObjectName("flat")
        self.btn_view.clicked.connect(self._toggle_view)
        header.add_widget(self.btn_view)
        self.btn_open = QPushButton("👁 Abrir")
        self.btn_open.setObjectName("flat")
        self.btn_open.setEnabled(False)
        self.btn_open.clicked.connect(self._open_selected)
        header.add_widget(self.btn_open)
        btn_add = QPushButton(f"＋ Añadir a {section_title}")
        btn_add.setObjectName("primary")
        btn_add.clicked.connect(self._add_entry)
        header.add_widget(btn_add)
        layout.addWidget(header)

        # Contenedor con dos vistas: tarjetas y tabla
        self.views = QStackedWidget()

        # Vista de tarjetas con scroll y rejilla
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(4, 4, 4, 4)
        self.grid.setSpacing(16)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.scroll.setWidget(self.grid_host)
        self.views.addWidget(self.scroll)

        # Vista de tabla con columnas
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Nombre", "ID", "Teléfono", "Gmail", "Enlace", "Archivos", "Descripción"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header_view.setStretchLastSection(True)
        for col, w in enumerate((220, 90, 130, 200, 160, 90, 260)):
            self.table.setColumnWidth(col, w)
        self.table.itemChanged.connect(self._on_cell_changed)
        self.table.itemSelectionChanged.connect(self._sync_open_btn)
        self._loading_table = False
        self.views.addWidget(self.table)

        layout.addWidget(self.views, 1)
        self._view_mode = "cards"

        self.refresh()

    def _count_label(self) -> QLabel:
        self.count_label = QLabel("")
        self.count_label.setObjectName("muted")
        return self.count_label

    def refresh(self) -> None:
        self.session.expire_all()
        # Limpiar rejilla
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        entries = media_ctrl.list_entries(self.session, self.section_key)
        self._entries = entries
        self.count_label.setText(f"{len(entries)} elemento(s)")

        # Vista tabla
        self._loading_table = True
        self.table.setRowCount(len(entries))
        for row, e in enumerate(entries):
            files = " ".join(x for x in (
                "🖼" if media_ctrl.media_abs_path(e.image_file) else "",
                "🎬" if media_ctrl.media_abs_path(e.video_file) else "",
                "🔗" if e.link else "",
            ) if x) or "—"
            values = [
                e.title, e.ref_id or "—", e.phone or "—", e.email or "—",
                e.link or "—", files, (e.description or "").replace("\n", " "),
            ]
            for col, val in enumerate(values):
                item = QTableWidgetItem(val)
                if col == 5:  # Archivos: solo lectura
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, e.id)
                self.table.setItem(row, col, item)
        self._loading_table = False

        # Vista tarjetas
        if not entries:
            empty = QLabel(
                f"<div style='text-align:center; padding:60px;'>"
                f"<span style='font-size:48px'>{'🏢' if self.section_key == 'agencia' else '🎓'}</span><br><br>"
                f"<b style='font-size:16px'>Nada por aquí todavía</b><br>"
                f"<span style='color:#888'>Pulsa «＋ Añadir» para crear la primera entrada con "
                f"icono, imagen o vídeo.</span></div>"
            )
            empty.setTextFormat(Qt.TextFormat.RichText)
            self.grid.addWidget(empty, 0, 0)
            return

        cols = self._columns()
        for i, entry in enumerate(entries):
            card = MediaCard(entry, self.accent, self._open_entry)
            self.grid.addWidget(card, i // cols, i % cols)

    def _toggle_view(self) -> None:
        self._view_mode = "table" if self._view_mode == "cards" else "cards"
        self.views.setCurrentIndex(1 if self._view_mode == "table" else 0)
        self.btn_view.setText("▦ Vista tarjetas" if self._view_mode == "table"
                              else "☰ Vista tabla")

    # Columna -> atributo del modelo
    _COL_ATTRS = {0: "title", 1: "ref_id", 2: "phone",
                  3: "email", 4: "link", 6: "description"}

    def _on_cell_changed(self, item: QTableWidgetItem) -> None:
        """Guarda en la BD el texto editado directamente en la tabla."""
        if self._loading_table or item.column() not in self._COL_ATTRS:
            return
        row_item = self.table.item(item.row(), 0)
        if not row_item:
            return
        entry_id = row_item.data(Qt.ItemDataRole.UserRole)
        entry = next((e for e in getattr(self, "_entries", []) if e.id == entry_id), None)
        if not entry:
            return
        attr = self._COL_ATTRS[item.column()]
        new_val = item.text().strip()
        if new_val == "—":
            new_val = ""
        if attr == "title" and not new_val:
            item.setText(entry.title)  # el título no puede quedar vacío
            return
        try:
            setattr(entry, attr, new_val)
            self.session.commit()
        except Exception as exc:  # noqa: BLE001
            self.session.rollback()
            item.setText(getattr(entry, attr) or "")
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Error", f"No se pudo guardar: {exc}")

    def _sync_open_btn(self) -> None:
        self.btn_open.setEnabled(bool(self.table.selectedItems()))

    def _open_selected(self) -> None:
        rows = {i.row() for i in self.table.selectedItems()}
        if rows:
            self._open_row(min(rows), 0)

    def _open_row(self, row: int, _col: int) -> None:
        item = self.table.item(row, 0)
        if not item:
            return
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        entry = next((e for e in getattr(self, "_entries", []) if e.id == entry_id), None)
        if entry:
            self._open_entry(entry)

    def _columns(self) -> int:
        width = max(400, self.scroll.viewport().width() - 20)
        return max(1, width // 270)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        cols = self._columns()
        if cols != getattr(self, "_last_cols", None):
            self._last_cols = cols
            self.refresh()

    def _add_entry(self) -> None:
        dlg = MediaEntryDialog(self, self.section_key)
        if dlg.exec() == MediaEntryDialog.DialogCode.Accepted:
            self.refresh()

    def _open_entry(self, entry: MediaEntry) -> None:
        # Releer en esta sesión por si el objeto está obsoleto
        fresh = self.session.get(MediaEntry, entry.id)
        dlg = MediaViewerDialog(self, fresh or entry, on_changed=self.refresh)
        dlg.exec()
