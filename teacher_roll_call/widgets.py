from __future__ import annotations

import math
import random

from PySide6.QtCore import QEasingCurve, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class StatCard(QFrame):
    def __init__(self, title: str, accent: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setProperty("accent", accent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(5)
        self.value_label = QLabel("0")
        self.value_label.setObjectName("statValue")
        title_label = QLabel(title)
        title_label.setObjectName("statTitle")
        layout.addWidget(self.value_label)
        layout.addWidget(title_label)

    def set_value(self, value: int | str) -> None:
        self.value_label.setText(str(value))


class EmptyState(QFrame):
    def __init__(self, title: str, text: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("emptyState")
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(10)
        icon = QLabel("名")
        icon.setObjectName("emptyIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading = QLabel(title)
        heading.setObjectName("emptyTitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body = QLabel(text)
        body.setObjectName("emptyText")
        body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.setWordWrap(True)
        layout.addStretch()
        layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(heading)
        layout.addWidget(body)
        layout.addStretch()


class RouletteWidget(QWidget):
    finished = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(360)
        self.names: list[str] = []
        self.position = 0.0
        self.start_position = 0.0
        self.target_position = 0.0
        self.elapsed = 0
        self.duration = 2800
        self.target_name = ""
        self.held_name = ""
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._tick)

    @property
    def spinning(self) -> bool:
        return self.timer.isActive()

    def set_names(self, names: list[str]) -> None:
        if self.spinning:
            return
        self.names = list(names)
        if self.held_name and self.held_name in self.names:
            # Refreshing the page after recording attendance must not move the
            # roulette away from the student it just selected.
            self.position = float(self.names.index(self.held_name))
        else:
            self.held_name = ""
            self.position = 0.0
        self.update()

    def clear_result(self) -> None:
        if self.spinning:
            return
        self.held_name = ""
        self.position = 0.0
        self.update()

    def spin(self, target_name: str | None = None) -> bool:
        if not self.names or self.spinning:
            return False
        # The previous result remains visible right up to the next spin.
        self.held_name = ""
        if target_name is not None and target_name in self.names:
            target_index = self.names.index(target_name)
        else:
            target_index = random.randrange(len(self.names))
        current_index = round(self.position) % len(self.names)
        forward = (target_index - current_index) % len(self.names)
        rounds = max(5, 28 // max(1, len(self.names)))
        self.start_position = self.position
        self.target_position = self.position + rounds * len(self.names) + forward
        self.target_name = self.names[target_index]
        self.elapsed = 0
        self.timer.start()
        return True

    def _tick(self) -> None:
        self.elapsed += self.timer.interval()
        progress = min(1.0, self.elapsed / self.duration)
        eased = QEasingCurve(QEasingCurve.Type.OutQuint).valueForProgress(progress)
        self.position = self.start_position + (self.target_position - self.start_position) * eased
        self.update()
        if progress >= 1.0:
            self.position = round(self.target_position)
            self.timer.stop()
            self.held_name = self.target_name
            self.update()
            self.finished.emit(self.target_name)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)

        background = QLinearGradient(rect.topLeft(), rect.bottomRight())
        background.setColorAt(0, QColor("#111b35"))
        background.setColorAt(1, QColor("#172447"))
        painter.setBrush(background)
        painter.setPen(QPen(QColor("#2b3d68"), 1))
        painter.drawRoundedRect(rect, 24, 24)

        center_y = rect.center().y()
        row_height = 76.0
        highlight = QRectF(rect.left() + 24, center_y - row_height / 2, rect.width() - 48, row_height)
        highlight_gradient = QLinearGradient(highlight.topLeft(), highlight.topRight())
        highlight_gradient.setColorAt(0, QColor(92, 220, 181, 32))
        highlight_gradient.setColorAt(0.5, QColor(92, 220, 181, 64))
        highlight_gradient.setColorAt(1, QColor(92, 220, 181, 32))
        painter.setBrush(highlight_gradient)
        painter.setPen(QPen(QColor("#5cdcb5"), 1.5))
        painter.drawRoundedRect(highlight, 18, 18)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#5cdcb5"))
        painter.drawEllipse(QRectF(rect.left() + 40, center_y - 4, 8, 8))
        painter.drawEllipse(QRectF(rect.right() - 48, center_y - 4, 8, 8))

        if not self.names:
            painter.setPen(QColor("#7f90b5"))
            painter.setFont(QFont("Microsoft YaHei UI", 16))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "请先选择一个有学生的班级")
            return

        base_index = math.floor(self.position)
        fraction = self.position - base_index
        for offset in range(-3, 4):
            index = (base_index + offset) % len(self.names)
            y = center_y + (offset - fraction) * row_height
            distance = abs(y - center_y) / row_height
            if distance > 2.7:
                continue
            alpha = int(max(30, 255 - distance * 92))
            size = int(max(13, 29 - distance * 5))
            weight = QFont.Weight.DemiBold if distance < 0.55 else QFont.Weight.Normal
            painter.setFont(QFont("Microsoft YaHei UI", size, weight))
            color = QColor("#f5f8ff") if distance < 0.55 else QColor("#b2bfdc")
            color.setAlpha(alpha)
            painter.setPen(color)
            text_rect = QRectF(rect.left() + 60, y - row_height / 2, rect.width() - 120, row_height)
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self.names[index])


class HistoryRow(QFrame):
    def __init__(self, name: str, time_text: str, status: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("historyRow")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        name_label = QLabel(name)
        name_label.setObjectName("historyName")
        time_label = QLabel(time_text)
        time_label.setObjectName("historyTime")
        status_label = QLabel(status)
        status_label.setObjectName("historyStatus")
        status_label.setProperty("status", status)
        layout.addWidget(name_label)
        layout.addStretch()
        layout.addWidget(time_label)
        layout.addWidget(status_label)
