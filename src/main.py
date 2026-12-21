"""Application entry point for Euclid's Elements Explorer."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from src.gui import EuclidMainWindow
from src.services import build_euclid_catalog


def main(argv: list[str] | None = None) -> int:
    """Launch the desktop application."""
    args = sys.argv if argv is None else argv
    app = QApplication(args)
    dag = build_euclid_catalog()
    window = EuclidMainWindow(dag)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())