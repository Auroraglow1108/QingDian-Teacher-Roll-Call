from __future__ import annotations

import sys

from PySide6.QtGui import QFont, QIcon, QPainter, QPixmap
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication

from .main_window import MainWindow
from .excel_importer import parse_roster
from .theme import APP_STYLE


def make_icon() -> QIcon:
    pixmap = QPixmap(128, 128)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(Qt.GlobalColor.white)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(4, 4, 120, 120, 28, 28)
    painter.setBrush("#172447")
    painter.drawRoundedRect(10, 10, 108, 108, 24, 24)
    painter.setPen("#5cdcb5")
    painter.setFont(QFont("Microsoft YaHei UI", 52, QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "点")
    painter.end()
    return QIcon(pixmap)


def run() -> int:
    if "--verify-import" in sys.argv:
        index = sys.argv.index("--verify-import")
        if index + 1 >= len(sys.argv):
            return 64
        try:
            result = parse_roster(sys.argv[index + 1])
            expected = int(sys.argv[index + 2]) if index + 2 < len(sys.argv) else 1
            return 0 if result.candidate_count == expected else 65
        except Exception:
            return 66
    app = QApplication(sys.argv)
    app.setApplicationName("清点")
    app.setApplicationDisplayName("清点·教师点名")
    app.setOrganizationName("QingDian")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(APP_STYLE)
    app.setWindowIcon(make_icon())
    window = MainWindow()
    window.setWindowIcon(make_icon())
    window.show()
    if "--smoke-test" in sys.argv:
        QTimer.singleShot(1200, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
