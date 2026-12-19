"""Widgets reutilizables: tarjetas de estadísticas, barras de aforo, etc."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget,
)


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
    def __init__(self, title: str, icon_text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout()
        if icon_text:
            icon = QLabel(icon_text)
            icon.setStyleSheet("font-size: 22px;")
            icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row.addWidget(icon)
        texts = QVBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setObjectName("cardTitle")
        self.value_label = QLabel("0")
        self.value_label.setObjectName("cardValue")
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
            self.bar.setProperty("danger", pct >= 90)
            self.bar.style().unpolish(self.bar)
            self.bar.style().polish(self.bar)
            self.label.setText(f"{confirmed} / {capacity} plazas ({pct}%)")
        else:
            self.bar.setValue(0)
            self.label.setText(f"{confirmed} asistentes (sin límite de aforo)")


class SectionHeader(QWidget):
    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(title)
        label.setObjectName("sectionTitle")
        layout.addWidget(label)
        layout.addStretch(1)
        self.actions_layout = layout

    def add_widget(self, w: QWidget) -> None:
        self.actions_layout.addWidget(w)
