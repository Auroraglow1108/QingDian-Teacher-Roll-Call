from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication


app = QApplication([])
image = QImage(256, 256, QImage.Format.Format_ARGB32)
image.fill(Qt.GlobalColor.transparent)
painter = QPainter(image)
painter.setRenderHint(QPainter.RenderHint.Antialiasing)
painter.setPen(Qt.PenStyle.NoPen)
painter.setBrush(QColor("#111a31"))
painter.drawRoundedRect(QRectF(8, 8, 240, 240), 56, 56)
painter.setBrush(QColor("#5cdcb5"))
painter.drawRoundedRect(QRectF(28, 28, 200, 200), 44, 44)
painter.setPen(QColor("#10213a"))
painter.setFont(QFont("Microsoft YaHei UI", 100, QFont.Weight.Bold))
painter.drawText(image.rect(), Qt.AlignmentFlag.AlignCenter, "点")
painter.end()
image.save("app_icon.ico")
