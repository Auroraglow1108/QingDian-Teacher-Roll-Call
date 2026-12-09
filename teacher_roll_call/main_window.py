from __future__ import annotations

import random
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QAction, QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QInputDialog,
)

from .database import Database
from .excel_importer import ImportResult, assess_name, normalize_name, normalize_text, parse_roster
from .widgets import EmptyState, HistoryRow, RouletteWidget, StatCard


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())


class ImportPreviewDialog(QDialog):
    def __init__(self, file_name: str, result: ImportResult, parent=None) -> None:
        super().__init__(parent)
        self.result = result
        self.setWindowTitle("导入前检查名单")
        self.setMinimumSize(940, 620)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 24)
        layout.setSpacing(14)

        title = QLabel("导入前检查名单")
        title.setObjectName("dialogTitle")
        info = QLabel(f"{file_name}\n请确认姓名和班级；可直接修改单元格，取消勾选则不会导入。")
        info.setObjectName("pageSubtitle")

        detection_text = "；".join(result.detections) if result.detections else "根据整列内容推断姓名列"
        detection = QLabel(f"识别依据：{detection_text}")
        detection.setObjectName("reviewDetection")
        detection.setWordWrap(True)

        tools = QHBoxLayout()
        self.summary = QLabel()
        self.summary.setObjectName("reviewSummary")
        select_all = QPushButton("全选")
        select_all.setObjectName("secondaryButton")
        select_high = QPushButton("仅选高置信")
        select_high.setObjectName("secondaryButton")
        select_none = QPushButton("取消全选")
        select_none.setObjectName("secondaryButton")
        select_all.clicked.connect(lambda: self._set_checks("all"))
        select_high.clicked.connect(lambda: self._set_checks("high"))
        select_none.clicked.connect(lambda: self._set_checks("none"))
        tools.addWidget(self.summary)
        tools.addStretch()
        tools.addWidget(select_all)
        tools.addWidget(select_high)
        tools.addWidget(select_none)

        self.table = QTableWidget(len(result.entries), 5)
        self.table.setObjectName("importReviewTable")
        self.table.setHorizontalHeaderLabels(["导入", "姓名", "班级", "来源", "识别结果"])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.SelectedClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        readonly = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        for row, entry in enumerate(result.entries):
            checked = QTableWidgetItem()
            checked.setFlags(readonly | Qt.ItemFlag.ItemIsUserCheckable)
            checked.setCheckState(Qt.CheckState.Checked if entry.include else Qt.CheckState.Unchecked)
            name = QTableWidgetItem(entry.name)
            class_name = QTableWidgetItem(entry.class_name)
            source = QTableWidgetItem(f"{entry.source_sheet} · 第 {entry.source_row} 行")
            source.setFlags(readonly)
            assessment = QTableWidgetItem()
            assessment.setFlags(readonly)
            self.table.setItem(row, 0, checked)
            self.table.setItem(row, 1, name)
            self.table.setItem(row, 2, class_name)
            self.table.setItem(row, 3, source)
            self.table.setItem(row, 4, assessment)
            self._refresh_assessment(row, entry.assessment)
        self.table.itemChanged.connect(self._item_changed)

        buttons = QHBoxLayout()
        cancel = QPushButton("取消")
        cancel.setObjectName("secondaryButton")
        confirm = QPushButton("确认导入")
        confirm.setObjectName("primaryButton")
        cancel.clicked.connect(self.reject)
        confirm.clicked.connect(self.accept)
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(confirm)

        layout.addWidget(title)
        layout.addWidget(info)
        layout.addWidget(detection)
        layout.addLayout(tools)
        layout.addWidget(self.table, 1)
        layout.addLayout(buttons)
        self._update_summary()

    def _refresh_assessment(self, row: int, assessment=None) -> None:
        assessment = assessment or assess_name(self.table.item(row, 1).text())
        item = self.table.item(row, 4)
        item.setText(f"{assessment.label} · {assessment.note}")
        item.setToolTip(assessment.note)
        color = "#ffffff"
        if not assessment.possible:
            color = "#ffeded"
        elif assessment.label != "高置信":
            color = "#fff8df"
        brush = QBrush(QColor(color))
        for column in range(self.table.columnCount()):
            self.table.item(row, column).setBackground(brush)

    def _item_changed(self, item: QTableWidgetItem) -> None:
        self.table.blockSignals(True)
        try:
            if item.column() == 1:
                self._refresh_assessment(item.row())
        finally:
            self.table.blockSignals(False)
        self._update_summary()

    def _set_checks(self, mode: str) -> None:
        self.table.blockSignals(True)
        try:
            for row in range(self.table.rowCount()):
                assessment = assess_name(self.table.item(row, 1).text())
                checked = mode == "all" or (mode == "high" and assessment.label == "高置信")
                self.table.item(row, 0).setCheckState(
                    Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
                )
        finally:
            self.table.blockSignals(False)
        self._update_summary()

    def _update_summary(self) -> None:
        selected = 0
        review = 0
        classes: set[str] = set()
        for row in range(self.table.rowCount()):
            if self.table.item(row, 0).checkState() != Qt.CheckState.Checked:
                continue
            selected += 1
            classes.add(normalize_text(self.table.item(row, 2).text()) or "导入班级")
            if assess_name(self.table.item(row, 1).text()).label != "高置信":
                review += 1
        suffix = f"，其中 {review} 项建议检查" if review else ""
        self.summary.setText(f"已选 {selected} 人 · {len(classes)} 个班级{suffix}")

    def selected_groups(self) -> dict[str, list[str]]:
        groups: dict[str, list[str]] = {}
        seen: dict[str, set[str]] = {}
        for row in range(self.table.rowCount()):
            if self.table.item(row, 0).checkState() != Qt.CheckState.Checked:
                continue
            name = normalize_name(self.table.item(row, 1).text())
            class_name = normalize_text(self.table.item(row, 2).text()) or "导入班级"
            key = name.casefold()
            seen.setdefault(class_name, set())
            if name and key not in seen[class_name]:
                groups.setdefault(class_name, []).append(name)
                seen[class_name].add(key)
        return groups

    def accept(self) -> None:
        checked_rows = [
            row for row in range(self.table.rowCount())
            if self.table.item(row, 0).checkState() == Qt.CheckState.Checked
        ]
        if not checked_rows:
            QMessageBox.warning(self, "尚未选择", "请至少勾选一名学生。")
            return
        blanks = [
            row + 1 for row in checked_rows
            if not normalize_name(self.table.item(row, 1).text())
            or not normalize_text(self.table.item(row, 2).text())
        ]
        if blanks:
            QMessageBox.warning(self, "内容不完整", f"第 {blanks[0]} 行的姓名或班级为空，请修改或取消勾选。")
            return
        unusual = [
            (row + 1, assess_name(self.table.item(row, 1).text()).note)
            for row in checked_rows
            if not assess_name(self.table.item(row, 1).text()).possible
        ]
        if unusual:
            row, reason = unusual[0]
            answer = QMessageBox.question(
                self,
                "仍有异常姓名",
                f"第 {row} 行：{reason}\n如果这是有效姓名，可以继续导入。是否继续？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        super().accept()


class MainWindow(QMainWindow):
    def __init__(self, db_path: Path | str | None = None) -> None:
        super().__init__()
        self.db = Database(db_path)
        self.current_class_id: int | None = None
        self.current_history_id: int | None = None
        self.called_names: dict[int, set[str]] = {}
        self.setWindowTitle("清点·教师点名 1.1.2")
        self.resize(1240, 800)
        self.setMinimumSize(1040, 680)
        self._build_ui()
        self.refresh_all()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("rootWindow")
        self.setCentralWidget(root)
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = self._build_sidebar()
        root_layout.addWidget(self.sidebar)
        self.pages = QStackedWidget()
        self.dashboard_page = self._build_dashboard_page()
        self.class_page = self._build_class_page()
        self.call_page = self._build_call_page()
        self.pages.addWidget(self.dashboard_page)
        self.pages.addWidget(self.class_page)
        self.pages.addWidget(self.call_page)
        root_layout.addWidget(self.pages, 1)

        import_action = QAction("导入名单", self)
        import_action.setShortcut("Ctrl+I")
        import_action.triggered.connect(self.import_file)
        self.addAction(import_action)

    def _build_sidebar(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("sidebar")
        frame.setFixedWidth(270)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(22, 24, 22, 20)
        layout.setSpacing(10)

        brand = QHBoxLayout()
        mark = QLabel("点")
        mark.setObjectName("brandMark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setFixedSize(46, 46)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(1)
        title = QLabel("清点")
        title.setObjectName("brandTitle")
        subtitle = QLabel("教师点名助手 1.1.2")
        subtitle.setObjectName("brandSubtitle")
        brand_text.addWidget(title)
        brand_text.addWidget(subtitle)
        brand.addWidget(mark)
        brand.addLayout(brand_text)
        brand.addStretch()
        layout.addLayout(brand)
        layout.addSpacing(18)

        self.dashboard_nav = QPushButton("总览")
        self.dashboard_nav.setObjectName("navButton")
        self.dashboard_nav.setCheckable(True)
        self.dashboard_nav.clicked.connect(self.show_dashboard)
        self.call_nav = QPushButton("随机点名")
        self.call_nav.setObjectName("navButton")
        self.call_nav.setCheckable(True)
        self.call_nav.clicked.connect(self.show_call_page)
        layout.addWidget(self.dashboard_nav)
        layout.addWidget(self.call_nav)
        layout.addSpacing(14)

        class_label = QLabel("我的班级")
        class_label.setObjectName("sidebarLabel")
        layout.addWidget(class_label)
        self.class_nav = QListWidget()
        self.class_nav.setObjectName("classNav")
        self.class_nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.class_nav.itemClicked.connect(self._sidebar_class_clicked)
        layout.addWidget(self.class_nav, 1)

        action_row = QHBoxLayout()
        add_class = QPushButton("新建班级")
        add_class.setObjectName("sidebarAction")
        add_class.clicked.connect(self.create_class)
        import_btn = QPushButton("导入名单")
        import_btn.setObjectName("sidebarAction")
        import_btn.clicked.connect(self.import_file)
        action_row.addWidget(add_class)
        action_row.addWidget(import_btn)
        layout.addLayout(action_row)
        return frame

    def _page_shell(self, title_text: str, subtitle_text: str) -> tuple[QWidget, QVBoxLayout, QHBoxLayout]:
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(38, 30, 38, 28)
        layout.setSpacing(20)
        header = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(3)
        title = QLabel(title_text)
        title.setObjectName("pageTitle")
        subtitle = QLabel(subtitle_text)
        subtitle.setObjectName("pageSubtitle")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addLayout(heading)
        header.addStretch()
        layout.addLayout(header)
        return page, layout, header

    def _build_dashboard_page(self) -> QWidget:
        page, layout, header = self._page_shell("今天好，老师", "管理班级与名单，随时开始一次课堂点名")
        import_btn = QPushButton("导入 Excel 名单")
        import_btn.setObjectName("primaryButton")
        import_btn.clicked.connect(self.import_file)
        header.addWidget(import_btn)

        stats = QHBoxLayout()
        stats.setSpacing(14)
        self.class_stat = StatCard("班级数", "blue")
        self.student_stat = StatCard("学生总数", "green")
        self.call_stat = StatCard("累计点名", "purple")
        stats.addWidget(self.class_stat)
        stats.addWidget(self.student_stat)
        stats.addWidget(self.call_stat)
        layout.addLayout(stats)

        panel = QFrame()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 20, 22, 20)
        panel_layout.setSpacing(12)
        row = QHBoxLayout()
        section = QLabel("班级列表")
        section.setObjectName("sectionTitle")
        new_btn = QPushButton("新建班级")
        new_btn.setObjectName("secondaryButton")
        new_btn.clicked.connect(self.create_class)
        row.addWidget(section)
        row.addStretch()
        row.addWidget(new_btn)
        panel_layout.addLayout(row)
        self.overview_list = QListWidget()
        self.overview_list.setObjectName("overviewList")
        self.overview_list.itemDoubleClicked.connect(self._overview_class_clicked)
        panel_layout.addWidget(self.overview_list)
        self.overview_empty = EmptyState("还没有班级", "新建班级，或导入一份 Excel 学生名单")
        panel_layout.addWidget(self.overview_empty)
        layout.addWidget(panel, 1)
        return page

    def _build_class_page(self) -> QWidget:
        page, layout, header = self._page_shell("班级名单", "查看、搜索和维护学生名单")
        heading = header.itemAt(0).layout()
        self.class_title_label = heading.itemAt(0).widget()
        self.class_subtitle_label = heading.itemAt(1).widget()
        rename_btn = QPushButton("重命名")
        rename_btn.setObjectName("secondaryButton")
        rename_btn.clicked.connect(self.rename_current_class)
        delete_btn = QPushButton("删除班级")
        delete_btn.setObjectName("dangerButton")
        delete_btn.clicked.connect(self.delete_current_class)
        header.addWidget(rename_btn)
        header.addWidget(delete_btn)

        controls = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索姓名或学号")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.refresh_students)
        self.student_name_input = QLineEdit()
        self.student_name_input.setPlaceholderText("输入学生姓名")
        self.student_name_input.returnPressed.connect(self.add_student)
        add_student = QPushButton("添加姓名")
        add_student.setObjectName("primaryButton")
        add_student.clicked.connect(self.add_student)
        controls.addWidget(self.search_input, 1)
        controls.addSpacing(12)
        controls.addWidget(self.student_name_input)
        controls.addWidget(add_student)
        layout.addLayout(controls)

        self.student_table = QTableWidget(0, 3)
        self.student_table.setHorizontalHeaderLabels(["姓名", "学号", "操作提示"])
        self.student_table.setAlternatingRowColors(True)
        self.student_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.student_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.student_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.student_table.verticalHeader().setVisible(False)
        self.student_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.student_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.student_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.student_table.doubleClicked.connect(self.call_selected_student)
        layout.addWidget(self.student_table, 1)

        footer = QHBoxLayout()
        self.student_count_label = QLabel("0 人")
        self.student_count_label.setObjectName("pageSubtitle")
        delete_student = QPushButton("删除选中学生")
        delete_student.setObjectName("dangerButton")
        delete_student.clicked.connect(self.delete_selected_student)
        call_student = QPushButton("点名选中同学")
        call_student.setObjectName("secondaryButton")
        call_student.clicked.connect(self.call_selected_student)
        random_call = QPushButton("随机点名")
        random_call.setObjectName("accentButton")
        random_call.clicked.connect(self.show_call_page)
        footer.addWidget(self.student_count_label)
        footer.addStretch()
        footer.addWidget(delete_student)
        footer.addWidget(call_student)
        footer.addWidget(random_call)
        layout.addLayout(footer)
        return page

    def _build_call_page(self) -> QWidget:
        page, layout, header = self._page_shell("随机点名", "让每一次点名都清晰、公平、有期待")
        self.call_class_combo = QComboBox()
        self.call_class_combo.setMinimumWidth(220)
        self.call_class_combo.currentIndexChanged.connect(self._call_class_changed)
        header.addWidget(self.call_class_combo)

        body = QHBoxLayout()
        body.setSpacing(18)
        left_panel = QFrame()
        left_panel.setObjectName("panel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(22, 20, 22, 20)
        left_layout.setSpacing(14)
        roll_header = QHBoxLayout()
        roll_title = QLabel("点名轮盘")
        roll_title.setObjectName("sectionTitle")
        self.round_label = QLabel("本轮已点 0 人")
        self.round_label.setObjectName("sectionHint")
        roll_header.addWidget(roll_title)
        roll_header.addStretch()
        roll_header.addWidget(self.round_label)
        left_layout.addLayout(roll_header)
        self.roulette = RouletteWidget()
        self.roulette.finished.connect(self._call_finished)
        left_layout.addWidget(self.roulette, 1)

        controls = QHBoxLayout()
        self.no_repeat_check = QCheckBox("本轮不重复")
        self.no_repeat_check.setChecked(True)
        reset_btn = QPushButton("重置本轮")
        reset_btn.setObjectName("secondaryButton")
        reset_btn.clicked.connect(self.reset_round)
        self.start_button = QPushButton("开始点名")
        self.start_button.setObjectName("accentButton")
        self.start_button.clicked.connect(lambda: self.start_call())
        controls.addWidget(self.no_repeat_check)
        controls.addStretch()
        controls.addWidget(reset_btn)
        controls.addWidget(self.start_button)
        left_layout.addLayout(controls)
        body.addWidget(left_panel, 3)

        right_panel = QFrame()
        right_panel.setObjectName("panel")
        right_panel.setMinimumWidth(320)
        right_panel.setMaximumWidth(380)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(20, 20, 20, 18)
        right_layout.setSpacing(12)
        latest = QLabel("本次结果")
        latest.setObjectName("sectionTitle")
        self.result_label = QLabel("等待开始")
        self.result_label.setObjectName("resultLabel")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setMinimumHeight(60)
        right_layout.addWidget(latest)
        right_layout.addWidget(self.result_label)

        status_row = QHBoxLayout()
        status_row.setSpacing(6)
        self.status_buttons: list[QPushButton] = []
        for status in ("到课", "迟到", "请假", "缺席"):
            button = QPushButton(status)
            button.setObjectName("statusButton")
            button.setEnabled(False)
            button.clicked.connect(lambda checked=False, value=status: self.set_current_status(value))
            self.status_buttons.append(button)
            status_row.addWidget(button)
        right_layout.addLayout(status_row)
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color:#e8ecf3;")
        right_layout.addWidget(divider)
        history_title = QLabel("最近点名")
        history_title.setObjectName("sectionTitle")
        right_layout.addWidget(history_title)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }")
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        self.history_layout = QVBoxLayout(scroll_content)
        self.history_layout.setContentsMargins(0, 0, 0, 0)
        self.history_layout.setSpacing(8)
        self.history_layout.addStretch()
        scroll.setWidget(scroll_content)
        right_layout.addWidget(scroll, 1)
        body.addWidget(right_panel, 1)
        layout.addLayout(body, 1)
        return page

    def refresh_all(self, select_class_id: int | None = None) -> None:
        classes = self.db.list_classes()
        summary = self.db.summary()
        self.class_stat.set_value(summary["classes"])
        self.student_stat.set_value(summary["students"])
        self.call_stat.set_value(summary["calls"])

        self.class_nav.blockSignals(True)
        self.class_nav.clear()
        self.overview_list.clear()
        for class_info in classes:
            text = f'{class_info["name"]}    {class_info["student_count"]} 人'
            nav_item = QListWidgetItem(text)
            nav_item.setData(Qt.ItemDataRole.UserRole, class_info["id"])
            self.class_nav.addItem(nav_item)
            overview_item = QListWidgetItem(f'{class_info["name"]}\n{class_info["student_count"]} 名学生  ·  双击查看名单')
            overview_item.setData(Qt.ItemDataRole.UserRole, class_info["id"])
            overview_item.setSizeHint(overview_item.sizeHint().expandedTo(self.overview_list.sizeHint()))
            self.overview_list.addItem(overview_item)
        self.class_nav.blockSignals(False)
        self.overview_empty.setVisible(not classes)
        self.overview_list.setVisible(bool(classes))

        old_id = select_class_id if select_class_id is not None else self.current_class_id
        self.call_class_combo.blockSignals(True)
        self.call_class_combo.clear()
        selected_combo = -1
        for index, class_info in enumerate(classes):
            self.call_class_combo.addItem(f'{class_info["name"]}  ({class_info["student_count"]}人)', class_info["id"])
            if class_info["id"] == old_id:
                selected_combo = index
        if selected_combo >= 0:
            self.call_class_combo.setCurrentIndex(selected_combo)
        self.call_class_combo.blockSignals(False)

        if old_id and any(item["id"] == old_id for item in classes):
            self.current_class_id = old_id
        elif classes:
            self.current_class_id = classes[0]["id"]
            self.call_class_combo.setCurrentIndex(0)
        else:
            self.current_class_id = None
        self.refresh_students()
        self.refresh_call_page()

    def _set_nav(self, dashboard=False, call=False) -> None:
        self.dashboard_nav.setChecked(dashboard)
        self.call_nav.setChecked(call)

    def show_dashboard(self) -> None:
        self.pages.setCurrentWidget(self.dashboard_page)
        self._set_nav(dashboard=True)
        self.refresh_all()

    def _sidebar_class_clicked(self, item: QListWidgetItem) -> None:
        self.open_class(int(item.data(Qt.ItemDataRole.UserRole)))

    def _overview_class_clicked(self, item: QListWidgetItem) -> None:
        self.open_class(int(item.data(Qt.ItemDataRole.UserRole)))

    def open_class(self, class_id: int) -> None:
        self.current_class_id = class_id
        self.pages.setCurrentWidget(self.class_page)
        self._set_nav()
        self.refresh_students()

    def create_class(self) -> None:
        name, ok = QInputDialog.getText(self, "新建班级", "班级名称：")
        if not ok:
            return
        try:
            class_id = self.db.add_class(name)
        except ValueError as exc:
            QMessageBox.warning(self, "无法新建", str(exc))
            return
        self.refresh_all(class_id)
        self.open_class(class_id)
        self.statusBar().showMessage(f"已新建班级：{name.strip()}", 3500)

    def rename_current_class(self) -> None:
        if not self.current_class_id:
            return
        current = next((c for c in self.db.list_classes() if c["id"] == self.current_class_id), None)
        if not current:
            return
        name, ok = QInputDialog.getText(self, "重命名班级", "新名称：", text=current["name"])
        if not ok:
            return
        try:
            self.db.rename_class(self.current_class_id, name)
        except ValueError as exc:
            QMessageBox.warning(self, "无法重命名", str(exc))
            return
        self.refresh_all(self.current_class_id)

    def delete_current_class(self) -> None:
        if not self.current_class_id:
            return
        current = next((c for c in self.db.list_classes() if c["id"] == self.current_class_id), None)
        if not current:
            return
        reply = QMessageBox.question(
            self,
            "删除班级",
            f'确定删除“{current["name"]}”吗？\n该班级的名单和点名记录也会被删除。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        class_id = self.current_class_id
        self.db.delete_class(class_id)
        self.called_names.pop(class_id, None)
        self.current_class_id = None
        self.refresh_all()
        self.show_dashboard()

    def add_student(self) -> None:
        if not self.current_class_id:
            QMessageBox.information(self, "请先选择班级", "新建或选择一个班级后再添加姓名。")
            return
        name = self.student_name_input.text()
        try:
            self.db.add_student(self.current_class_id, name)
        except ValueError as exc:
            QMessageBox.warning(self, "无法添加", str(exc))
            return
        self.student_name_input.clear()
        self.refresh_all(self.current_class_id)
        self.pages.setCurrentWidget(self.class_page)
        self.refresh_students()

    def refresh_students(self) -> None:
        self.student_table.setRowCount(0)
        if not self.current_class_id:
            self.class_title_label.setText("班级名单")
            self.class_subtitle_label.setText("请先选择一个班级")
            self.student_count_label.setText("0 人")
            return
        classes = self.db.list_classes()
        current = next((c for c in classes if c["id"] == self.current_class_id), None)
        if not current:
            return
        students = self.db.list_students(self.current_class_id)
        search = self.search_input.text().strip().casefold()
        visible = [s for s in students if not search or search in s["name"].casefold() or search in s["student_no"].casefold()]
        self.class_title_label.setText(current["name"])
        self.class_subtitle_label.setText(f'{len(students)} 名学生，双击表格中的姓名可直接点名')
        self.student_count_label.setText(f"显示 {len(visible)} / {len(students)} 人")
        self.student_table.setRowCount(len(visible))
        for row, student in enumerate(visible):
            name_item = QTableWidgetItem(student["name"])
            name_item.setData(Qt.ItemDataRole.UserRole, student["id"])
            self.student_table.setItem(row, 0, name_item)
            self.student_table.setItem(row, 1, QTableWidgetItem(student["student_no"] or "—"))
            hint = QTableWidgetItem("双击直接点名")
            hint.setForeground(Qt.GlobalColor.gray)
            self.student_table.setItem(row, 2, hint)

    def delete_selected_student(self) -> None:
        row = self.student_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "请选择学生", "请先在名单中选中一名学生。")
            return
        item = self.student_table.item(row, 0)
        reply = QMessageBox.question(self, "删除姓名", f'确定从名单中删除“{item.text()}”吗？')
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_student(int(item.data(Qt.ItemDataRole.UserRole)))
            self.refresh_all(self.current_class_id)
            self.pages.setCurrentWidget(self.class_page)

    def call_selected_student(self) -> None:
        row = self.student_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "请选择学生", "请先在名单中选中一名学生。")
            return
        name = self.student_table.item(row, 0).text()
        self.show_call_page()
        QTimer.singleShot(180, lambda: self.start_call(name))

    def import_file(self) -> None:
        file_name, _ = QFileDialog.getOpenFileName(
            self,
            "选择学生名单",
            "",
            "Excel / CSV 名单 (*.xlsx *.xlsm *.csv);;Excel 工作簿 (*.xlsx *.xlsm);;CSV 文件 (*.csv)",
        )
        if not file_name:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            result = parse_roster(file_name)
        except Exception as exc:
            QMessageBox.critical(self, "导入失败", f"无法读取这份名单：\n{exc}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        if not result.entries:
            QMessageBox.warning(
                self,
                "未找到姓名",
                "没有识别到学生姓名。\n请检查姓名列是否有实际数据；推荐使用“姓名”“学生姓名”“Name”或“氏名”作为列标题。",
            )
            return
        dialog = ImportPreviewDialog(Path(file_name).name, result, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        groups = dialog.selected_groups()
        total_added = 0
        total_skipped = 0
        last_class_id = None
        for class_name, names in groups.items():
            last_class_id = self.db.ensure_class(class_name)
            added, skipped = self.db.import_students(last_class_id, names)
            total_added += added
            total_skipped += skipped
        self.refresh_all(last_class_id)
        self.show_dashboard()
        message = f"已导入 {total_added} 名学生"
        if total_skipped:
            message += f"，跳过 {total_skipped} 个重复姓名"
        self.statusBar().showMessage(message, 6000)
        QMessageBox.information(self, "导入完成", message)

    def show_call_page(self) -> None:
        if self.current_class_id:
            index = self.call_class_combo.findData(self.current_class_id)
            if index >= 0:
                self.call_class_combo.setCurrentIndex(index)
        self.pages.setCurrentWidget(self.call_page)
        self._set_nav(call=True)
        self.refresh_call_page()

    def _call_class_changed(self, index: int) -> None:
        class_id = self.call_class_combo.itemData(index)
        if class_id is not None:
            self.current_class_id = int(class_id)
        self.current_history_id = None
        self.result_label.setText("等待开始")
        self.roulette.clear_result()
        self.refresh_call_page()

    def refresh_call_page(self) -> None:
        if not self.current_class_id:
            self.roulette.set_names([])
            self.start_button.setEnabled(False)
            self.round_label.setText("本轮已点 0 人")
            self._refresh_history([])
            return
        students = self.db.list_students(self.current_class_id)
        self.roulette.set_names([s["name"] for s in students])
        self.start_button.setEnabled(bool(students) and not self.roulette.spinning)
        called = self.called_names.setdefault(self.current_class_id, set())
        self.round_label.setText(f"本轮已点 {len(called)} / {len(students)} 人")
        self._refresh_history(self.db.list_history(self.current_class_id))

    def start_call(self, target_name: str | None = None) -> None:
        if not self.current_class_id or self.roulette.spinning:
            return
        students = self.db.list_students(self.current_class_id)
        if not students:
            QMessageBox.information(self, "名单为空", "请先为这个班级添加学生。")
            return
        called = self.called_names.setdefault(self.current_class_id, set())
        if target_name:
            candidates = students
        elif self.no_repeat_check.isChecked():
            candidates = [s for s in students if s["name"] not in called]
            if not candidates:
                QMessageBox.information(self, "本轮已完成", "这个班级本轮已全部点过，可以重置本轮后继续。")
                return
        else:
            candidates = students
        names = [s["name"] for s in candidates]
        self.roulette.set_names(names)
        chosen = target_name if target_name in names else random.choice(names)
        self.current_history_id = None
        self.result_label.setText("正在选择…")
        for button in self.status_buttons:
            button.setEnabled(False)
        self.start_button.setEnabled(False)
        self.call_class_combo.setEnabled(False)
        self.roulette.spin(chosen)

    def _call_finished(self, name: str) -> None:
        if not self.current_class_id:
            return
        students = self.db.list_students(self.current_class_id)
        student = next((s for s in students if s["name"] == name), None)
        self.current_history_id = self.db.record_call(
            self.current_class_id,
            student["id"] if student else None,
            name,
        )
        self.called_names.setdefault(self.current_class_id, set()).add(name)
        self.result_label.setText(name)
        self.start_button.setEnabled(True)
        self.call_class_combo.setEnabled(True)
        for button in self.status_buttons:
            button.setEnabled(True)
        self.refresh_call_page()
        self.pages.setCurrentWidget(self.call_page)

    def set_current_status(self, status: str) -> None:
        if self.current_history_id is None:
            return
        self.db.update_call_status(self.current_history_id, status)
        self.statusBar().showMessage(f"已标记为：{status}", 2500)
        self._refresh_history(self.db.list_history(self.current_class_id))

    def reset_round(self) -> None:
        if self.current_class_id:
            self.called_names[self.current_class_id] = set()
            self.refresh_call_page()
            self.statusBar().showMessage("已重置本轮点名", 2500)

    def _refresh_history(self, history: list[dict]) -> None:
        clear_layout(self.history_layout)
        if not history:
            empty = QLabel("暂无点名记录")
            empty.setObjectName("pageSubtitle")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setMinimumHeight(80)
            self.history_layout.addWidget(empty)
        else:
            for entry in history:
                try:
                    time_text = datetime.fromisoformat(entry["called_at"]).strftime("%m-%d %H:%M")
                except ValueError:
                    time_text = entry["called_at"]
                self.history_layout.addWidget(HistoryRow(entry["student_name"], time_text, entry["status"]))
        self.history_layout.addStretch()
