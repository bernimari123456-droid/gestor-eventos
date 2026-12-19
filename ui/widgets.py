"""Widgets reutilizables: tarjetas de estadísticas, barras de aforo, etc."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget,
)

# Color de acento por sección de la app
PAGE_ACCENTS = {
    "dashboard": "#4cc2ff",
    "people": "#6ccb5f",
    "events": "#ff9f43",
    "tools": "#b388ff",
    "agencia": "#ec407a",
    "capacitacion": "#26c6da",
}

AVATAR_PALETTE = [
    "#4cc2ff", "#6ccb5f", "#ff9f43", "#b388ff",
    "#ef5350", "#26c6da", "#ec407a", "#8d6e63",
]


class Card(QFrame):
    """Contenedor con aspecto de tarjeta redondeada."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setStyleSheet(
            "QFrame#card { background: rgba(128,128,128,18); border: 1px solid rgba(128,128,128,45);"
            " border-radius: 10px; }"
        )
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(16, 14, 16, 14)
        self._layout.setSpacing(6)

    def layout_(self) -> QVBoxLayout:
        return self._layout


class StatCard(Card):
    def __init__(self, title: str, icon_text: str = "", accent: str = "#4cc2ff",
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout()
        if icon_text:
            icon = QLabel(icon_text)
            icon.setStyleSheet(
                f"font-size: 22px; background: {accent}22; border-radius: 10px; padding: 6px;"
            )
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row.addWidget(icon)
        texts = QVBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setObjectName("cardTitle")
        self.value_label = QLabel("0")
        self.value_label.setObjectName("cardValue")
        self.value_label.setStyleSheet(f"color: {accent};")
        texts.addWidget(self.title_label)
        texts.addWidget(self.value_label)
        row.addLayout(texts, 1)
        self._layout.addLayout(row)
        self._layout.addStretch(1)

    def set_value(self, value: str | int | float) -> None:
        self.value_label.setText(str(value))


class CapacityBar(QWidget):
    """Barra de progreso de aforo con etiqueta de ocupación."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.label = QLabel("")
        self.label.setObjectName("muted")
        layout.addWidget(self.bar)
        layout.addWidget(self.label)

    def set_values(self, confirmed: int, capacity: int | None) -> None:
        if capacity:
            pct = min(100, int(100 * confirmed / capacity))
            self.bar.setValue(pct)
            color = "#6ccb5f" if pct < 70 else ("#ff9f43" if pct < 90 else "#e81123")
            self.bar.setStyleSheet(
                f"QProgressBar::chunk {{ background: {color}; border-radius: 5px; }}"
            )
            self.label.setText(f"{confirmed} / {capacity} plazas ({pct}%)")
        else:
            self.bar.setValue(0)
            self.label.setText(f"{confirmed} asistentes (sin límite de aforo)")


class SectionHeader(QWidget):
    def __init__(self, title: str, accent: str = "#4cc2ff", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        texts = QVBoxLayout()
        texts.setSpacing(4)
        label = QLabel(title)
        label.setObjectName("sectionTitle")
        bar = QFrame()
        bar.setFixedHeight(3)
        bar.setFixedWidth(56)
        bar.setStyleSheet(f"background: {accent}; border-radius: 2px;")
        texts.addWidget(label)
        texts.addWidget(bar)
        layout.addLayout(texts)
        layout.addStretch(1)
        self.actions_layout = layout

    def add_widget(self, w: QWidget) -> None:
        self.actions_layout.addWidget(w)


class Avatar(QWidget):
    """Circulo de color con iniciales + nombre, para listas de personas."""

    def __init__(self, full_name: str, label: str | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(10)

        color = AVATAR_PALETTE[sum(ord(c) for c in full_name) % len(AVATAR_PALETTE)]
        initials = "".join(w[0] for w in full_name.split()[:2]).upper() or "?"
        circle = QLabel(initials)
        circle.setFixedSize(28, 28)
        circle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        circle.setStyleSheet(
            f"background: {color}; color: white; border-radius: 14px; font-weight: 700; font-size: 11px;"
        )
        name = QLabel(label if label is not None else full_name)
        layout.addWidget(circle)
        layout.addWidget(name, 1)
        layout.addStretch(0)
