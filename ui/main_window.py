"""Ventana principal con barra lateral de navegación."""
from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from ui.pages import (
    DashboardPage, EventsPage, MediaSectionPage, PeoplePage, ToolsPage,
)
from ui.theme import FONT_SIZES, apply_theme

ORG = "GestorEventos"
APP = "GestorEventos"


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Gestor de Eventos y Personas")
        self.resize(1180, 720)

        settings = QSettings(ORG, APP)
        self._theme = settings.value("theme", "dark")
        self._font_size = int(settings.value("font_size", 13))

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- Barra lateral ---
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(10, 16, 10, 16)
        side.setSpacing(4)

        app_title = QLabel("Gestor de Eventos")
        app_title.setStyleSheet("font-size: 16px; font-weight: 700; padding: 4px 10px 14px 10px;")
        side.addWidget(app_title)

        self.nav_buttons: list[QPushButton] = []
        definitions = [
            ("dashboard", "Inicio", "📊", DashboardPage),
            ("people", "Personas", "👥", PeoplePage),
            ("events", "Eventos", "📅", EventsPage),
            ("agencia", "Agencia", "🏢", lambda: MediaSectionPage("agencia", "Agencia")),
            ("capacitacion", "Capacitación", "🎓", lambda: MediaSectionPage("capacitacion", "Capacitación")),
            ("tools", "Herramientas", "🛠", ToolsPage),
        ]
        for i, (page_key, label, icon, cls) in enumerate(definitions):
            btn = QPushButton(f"{icon}  {label}")
            btn.setObjectName("navButton")
            btn.setProperty("page", page_key)
            btn.setCheckable(True)
            btn.clicked.connect(lambda _c, idx=i: self._switch(idx))
            self.nav_buttons.append(btn)
            side.addWidget(btn)

        side.addStretch(1)

        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("navButton")
        self.theme_btn.clicked.connect(self._toggle_theme)
        side.addWidget(self.theme_btn)

        # --- Área central ---
        central = QWidget()
        central.setObjectName("central")
        cl = QVBoxLayout(central)
        cl.setContentsMargins(0, 0, 0, 0)
        self.pages = QStackedWidget()
        for _, _, _, cls in definitions:
            self.pages.addWidget(cls())
        cl.addWidget(self.pages)

        root.addWidget(sidebar)
        root.addWidget(central, 1)

        self._apply_appearance()
        self._switch(0)

    # -- Apariencia -------------------------------------------------------
    def _apply_appearance(self) -> None:
        app = QApplication.instance()
        apply_theme(app, self._theme, self._font_size)
        self.theme_btn.setText("☀️  Modo claro" if self._theme == "dark" else "🌙  Modo oscuro")
        for i in range(self.pages.count()):
            page = self.pages.widget(i)
            if hasattr(page, "sync_appearance"):
                page.sync_appearance(self._theme, self._font_size)

    def set_theme(self, theme: str) -> None:
        if theme in ("dark", "light") and theme != self._theme:
            self._theme = theme
            QSettings(ORG, APP).setValue("theme", theme)
            self._apply_appearance()

    def set_font_size(self, px: int) -> None:
        px = max(9, int(px))
        if px != self._font_size:
            self._font_size = px
            QSettings(ORG, APP).setValue("font_size", px)
            self._apply_appearance()

    def font_size_label_for(self, px: int) -> str | None:
        for name, size in FONT_SIZES.items():
            if size == px:
                return name
        return None

    def _toggle_theme(self) -> None:
        self.set_theme("light" if self._theme == "dark" else "dark")

    # -- Navegación ---------------------------------------------------------
    def _switch(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        page = self.pages.widget(index)
        if hasattr(page, "refresh"):
            page.refresh()
