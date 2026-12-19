"""Página de herramientas: backup, exportaciones y datos de ejemplo."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from controllers import reports
from database.seed import seed_if_empty
from database.session import get_session_factory
from ui.theme import FONT_SIZES
from ui.widgets import PAGE_ACCENTS, Card, SectionHeader


class ToolsPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.session = get_session_factory()()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)
        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        title = SectionHeader("Herramientas y datos", accent=PAGE_ACCENTS["tools"])
        layout.addWidget(title)

        # --- Apariencia ---
        app_card = Card()
        al = app_card.layout_()
        al.addWidget(self._label("Apariencia", True))
        row0 = QHBoxLayout()
        row0.addWidget(QLabel("Tema:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Oscuro", "dark")
        self.theme_combo.addItem("Claro", "light")
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        row0.addWidget(self.theme_combo)
        row0.addSpacing(20)
        row0.addWidget(QLabel("Tamaño de letra:"))
        self.font_combo = QComboBox()
        for name, px in FONT_SIZES.items():
            self.font_combo.addItem(name, px)
        self.font_combo.currentIndexChanged.connect(self._on_font_changed)
        row0.addWidget(self.font_combo)
        row0.addStretch(1)
        al.addLayout(row0)
        layout.addWidget(app_card)

        # --- Orden de las secciones ---
        order_card = Card()
        ol = order_card.layout_()
        ol.addWidget(self._label("Orden de las secciones", True))
        ol.addWidget(self._label("Usa las flechas para subir o bajar cada sección en el menú lateral."))
        self.order_container = QWidget()
        self.order_layout = QVBoxLayout(self.order_container)
        self.order_layout.setContentsMargins(0, 6, 0, 0)
        self.order_layout.setSpacing(6)
        ol.addWidget(self.order_container)
        layout.addWidget(order_card)

        # --- Copias de seguridad ---
        backup_card = Card()
        bl = backup_card.layout_()
        bl.addWidget(self._label("Copia de seguridad de la base de datos", True))
        bl.addWidget(self._label("Se guarda una copia con fecha y hora en la carpeta de datos de la aplicación."))
        row = QHBoxLayout()
        btn_backup = QPushButton("💾 Crear copia de seguridad ahora")
        btn_backup.clicked.connect(self._backup)
        btn_backups = QPushButton("📂 Ver carpeta de copias")
        btn_backups.clicked.connect(self._open_backups)
        row.addWidget(btn_backup)
        row.addWidget(btn_backups)
        row.addStretch(1)
        bl.addLayout(row)
        layout.addWidget(backup_card)

        # --- Exportación ---
        export_card = Card()
        el = export_card.layout_()
        el.addWidget(self._label("Exportar a Excel (.xlsx)", True))
        row2 = QHBoxLayout()
        btn_people = QPushButton("⬇ Exportar directorio de personas")
        btn_people.clicked.connect(self._export_people)
        row2.addWidget(btn_people)
        row2.addStretch(1)
        el.addLayout(row2)
        el.addWidget(self._label("La lista de asistentes de cada evento se exporta desde su ventana de gestión."))
        layout.addWidget(export_card)

        # --- Datos de ejemplo ---
        seed_card = Card()
        sl = seed_card.layout_()
        sl.addWidget(self._label("Datos de ejemplo", True))
        sl.addWidget(self._label("Carga 15 personas y 5 eventos de prueba. Solo funciona si la base de datos está vacía."))
        row3 = QHBoxLayout()
        btn_seed = QPushButton("✨ Cargar datos de ejemplo")
        btn_seed.clicked.connect(self._seed)
        row3.addWidget(btn_seed)
        row3.addStretch(1)
        sl.addLayout(row3)
        layout.addWidget(seed_card)

        layout.addStretch(1)

        mw = self.window()
        if hasattr(mw, "_theme"):
            self.sync_appearance(mw._theme, mw._font_size)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # Las filas de orden necesitan que la página ya esté dentro de MainWindow
        if self.order_layout.count() == 0:
            self._build_order_rows()

    # -- Orden de secciones --------------------------------------------------
    def _build_order_rows(self) -> None:
        while self.order_layout.count():
            item = self.order_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        mw = self.window()
        if not hasattr(mw, "section_keys"):
            return
        for key in mw.section_keys():
            row = QHBoxLayout()
            lbl = QLabel(mw.section_label(key))
            lbl.setStyleSheet("font-weight: 600;")
            row.addWidget(lbl)
            row.addStretch(1)
            up = QPushButton("▲")
            up.setFixedWidth(34)
            up.setEnabled(mw.can_move(key, -1))
            up.clicked.connect(lambda _c, k=key: self._move(k, -1))
            down = QPushButton("▼")
            down.setFixedWidth(34)
            down.setEnabled(mw.can_move(key, +1))
            down.clicked.connect(lambda _c, k=key: self._move(k, +1))
            row.addWidget(up)
            row.addWidget(down)
            wrap = QWidget()
            wrap.setLayout(row)
            self.order_layout.addWidget(wrap)

    def _move(self, key: str, delta: int) -> None:
        mw = self.window()
        if hasattr(mw, "move_section"):
            mw.move_section(key, delta)
        self._build_order_rows()

    # -- Apariencia ---------------------------------------------------------
    def sync_appearance(self, theme: str, font_px: int) -> None:
        """Actualiza los combos sin disparar los signals (lo llama MainWindow)."""
        self.theme_combo.blockSignals(True)
        idx = self.theme_combo.findData(theme)
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        self.theme_combo.blockSignals(False)

        self.font_combo.blockSignals(True)
        idx = self.font_combo.findData(font_px)
        if idx >= 0:
            self.font_combo.setCurrentIndex(idx)
        self.font_combo.blockSignals(False)

    def _on_theme_changed(self) -> None:
        mw = self.window()
        if hasattr(mw, "set_theme"):
            mw.set_theme(self.theme_combo.currentData())

    def _on_font_changed(self) -> None:
        mw = self.window()
        if hasattr(mw, "set_font_size"):
            mw.set_font_size(self.font_combo.currentData())

    def _label(self, text: str, bold: bool = False) -> QLabel:
        lbl = QLabel(text)
        if bold:
            lbl.setStyleSheet("font-weight: 600;")
        lbl.setWordWrap(True)
        return lbl

    def _backup(self) -> None:
        try:
            path = reports.create_backup()
            QMessageBox.information(self, "Copia creada", f"Copia de seguridad guardada en:\n{path}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error", str(exc))

    def _open_backups(self) -> None:
        import os
        folder = reports.backup_path()
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)  # noqa: S606 - Windows

    def _export_people(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Carpeta de destino")
        if not folder:
            return
        try:
            path = reports.export_all_people_excel(self.session, folder)
            QMessageBox.information(self, "Exportación completada", f"Archivo generado en:\n{path}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error al exportar", str(exc))

    def _seed(self) -> None:
        seeded = seed_if_empty()
        if seeded:
            QMessageBox.information(self, "Datos cargados", "Se han cargado 15 personas y 5 eventos de ejemplo.")
        else:
            QMessageBox.information(self, "Sin cambios", "La base de datos ya contiene datos; no se cargó nada.")
