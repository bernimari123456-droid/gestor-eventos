"""Ventana principal con barra lateral de navegación ordenable."""
from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from ui.pages import (
    DashboardPage, EventsPage, MediaSectionPage, PeoplePage, ToolsPage,
)
from ui.theme import apply_theme

ORG = "GestorEventos"
APP = "GestorEventos"

# Definición de secciones: (clave, etiqueta, icono, fábrica de página)
SECTION_DEFS = [
    ("dashboard", "Inicio", "📊", DashboardPage),
    ("people", "Personas", "👥", PeoplePage),
    ("events", "Eventos", "📅", EventsPage),
    ("agencia", "Agencia", "🏢", lambda: MediaSectionPage("agencia", "Agencia")),
    ("capacitacion", "Capacitación", "🎓", lambda: MediaSectionPage("capacitacion", "Capacitación")),
    ("tools", "Herramientas", "🛠", ToolsPage),
]
SECTION_LABELS = {k: f"{icon}  {label}" for k, label, icon, _ in SECTION_DEFS}


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Gestor de Eventos y Personas")
        self.resize(1180, 720)

        settings = QSettings(ORG, APP)
        self._theme = settings.value("theme", "light")
        self._font_size = int(settings.value("font_size", 13))

        # Orden de secciones guardado (o el predeterminado)
        saved = (settings.value("nav_order", "") or "").split(",")
        known = [k for k, _, _, _ in SECTION_DEFS]
        self._order = [k for k in saved if k in known]
        self._order += [k for k in known if k not in self._order]

        # Crear todas las páginas una sola vez
        self._page_widgets: dict[str, QWidget] = {
            k: factory() for k, _, _, factory in SECTION_DEFS
        }
        self._current_key = self._order[0]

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

        self.nav_layout = QVBoxLayout()
        self.nav_layout.setSpacing(4)
        side.addLayout(self.nav_layout)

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
        for key in self._order:
            self.pages.addWidget(self._page_widgets[key])
        cl.addWidget(self.pages)

        root.addWidget(sidebar)
        root.addWidget(central, 1)

        self.nav_buttons: dict[str, QPushButton] = {}
        self._build_nav_buttons()
        self._apply_appearance()
        self._switch_key(self._current_key)

    # -- Navegación ---------------------------------------------------------
    def _build_nav_buttons(self) -> None:
        # Vaciar layout de navegación
        while self.nav_layout.count():
            item = self.nav_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.nav_buttons = {}
        for key in self._order:
            btn = QPushButton(SECTION_LABELS[key])
            btn.setObjectName("navButton")
            btn.setProperty("page", key)
            btn.setCheckable(True)
            btn.clicked.connect(lambda _c, k=key: self._switch_key(k))
            self.nav_buttons[key] = btn
            self.nav_layout.addWidget(btn)

    def _switch_key(self, key: str) -> None:
        self._current_key = key
        index = self._order.index(key)
        self.pages.setCurrentIndex(index)
        for k, btn in self.nav_buttons.items():
            active = "true" if k == key else "false"
            btn.setProperty("active", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        page = self._page_widgets[key]
        if hasattr(page, "refresh"):
            page.refresh()

    def section_keys(self) -> list[str]:
        return list(self._order)

    def section_label(self, key: str) -> str:
        return SECTION_LABELS[key]

    def can_move(self, key: str, delta: int) -> bool:
        i = self._order.index(key)
        return 0 <= i + delta < len(self._order)

    def move_section(self, key: str, delta: int) -> None:
        i = self._order.index(key)
        j = i + delta
        if not (0 <= j < len(self._order)):
            return
        self._order[i], self._order[j] = self._order[j], self._order[i]
        QSettings(ORG, APP).setValue("nav_order", ",".join(self._order))
        self._rebuild_layout()

    def _rebuild_layout(self) -> None:
        # Reordenar páginas en el stacked widget
        for i, key in enumerate(self._order):
            w = self._page_widgets[key]
            self.pages.removeWidget(w)
            self.pages.insertWidget(i, w)
        self._build_nav_buttons()
        self._switch_key(self._current_key)

    # -- Apariencia ---------------------------------------------------------
    def _apply_appearance(self) -> None:
        app = QApplication.instance()
        apply_theme(app, self._theme, self._font_size)
        self.theme_btn.setText("☀️  Modo claro" if self._theme == "dark" else "🌙  Modo oscuro")
        for page in self._page_widgets.values():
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

    def _toggle_theme(self) -> None:
        self.set_theme("light" if self._theme == "dark" else "dark")
