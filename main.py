"""Gestor de Eventos y Personas — punto de entrada."""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

# Asegurar que el directorio del proyecto está en sys.path (también al empaquetar)
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def main() -> int:
    from PySide6.QtWidgets import QApplication

    from database.seed import seed_if_empty
    from database.session import init_db
    from ui.main_window import MainWindow
    from ui.theme import apply_theme

    init_db()
    seed_if_empty()  # carga datos de ejemplo la primera vez

    app = QApplication(sys.argv)
    app.setApplicationName("Gestor de Eventos")
    app.setOrganizationName("GestorEventos")
    apply_theme(app, "dark")

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        traceback.print_exc()
        raise
