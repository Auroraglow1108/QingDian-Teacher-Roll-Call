APP_STYLE = r"""
* {
    font-family: "Microsoft YaHei UI", "Segoe UI";
    color: #1c2942;
}
QMainWindow, QWidget#rootWindow { background: #f4f7fc; }
QFrame#sidebar { background: #111a31; border: none; }
QLabel#brandMark {
    background: #5cdcb5; color: #10213a; border-radius: 12px;
    font-size: 20px; font-weight: 800;
}
QLabel#brandTitle { color: #f7f9ff; font-size: 19px; font-weight: 700; }
QLabel#brandSubtitle { color: #8191b2; font-size: 11px; }
QLabel#sidebarLabel { color: #6f80a4; font-size: 11px; font-weight: 700; }
QPushButton#navButton {
    background: transparent; color: #aebbd5; border: none; border-radius: 10px;
    text-align: left; padding: 11px 14px; font-size: 14px;
}
QPushButton#navButton:hover { background: #1a2745; color: #ffffff; }
QPushButton#navButton:checked { background: #213251; color: #ffffff; font-weight: 700; }
QListWidget#classNav {
    background: transparent; border: none; outline: none; color: #adbad4;
    padding: 2px;
}
QListWidget#classNav::item { padding: 11px 12px; margin: 2px 0; border-radius: 9px; }
QListWidget#classNav::item:hover { background: #192642; color: #ffffff; }
QListWidget#classNav::item:selected { background: #263959; color: #ffffff; }
QPushButton#sidebarAction {
    background: #1b2947; color: #dbe5f7; border: 1px solid #2b3d61;
    border-radius: 10px; padding: 10px 8px; font-weight: 600;
}
QPushButton#sidebarAction:hover { background: #24375a; border-color: #5cdcb5; }
QWidget#page { background: transparent; }
QLabel#pageTitle { color: #17233b; font-size: 27px; font-weight: 800; }
QLabel#pageSubtitle { color: #74819a; font-size: 13px; }
QFrame#statCard, QFrame#panel, QFrame#historyRow, QFrame#emptyState {
    background: #ffffff; border: 1px solid #e4e9f2; border-radius: 16px;
}
QLabel#statValue { color: #17233b; font-size: 30px; font-weight: 800; }
QLabel#statTitle { color: #7a879d; font-size: 12px; }
QLabel#sectionTitle { color: #25324a; font-size: 16px; font-weight: 700; }
QLabel#sectionHint { color: #8793a8; font-size: 12px; }
QPushButton#primaryButton {
    background: #315be8; color: #ffffff; border: none; border-radius: 10px;
    padding: 10px 18px; font-weight: 700;
}
QPushButton#primaryButton:hover { background: #244cd4; }
QPushButton#primaryButton:disabled { background: #aab5cd; }
QPushButton#accentButton {
    background: #5cdcb5; color: #10213a; border: none; border-radius: 12px;
    padding: 12px 24px; font-size: 15px; font-weight: 800;
}
QPushButton#accentButton:hover { background: #46cba2; }
QPushButton#accentButton:disabled { background: #b9cec8; color: #72857f; }
QPushButton#secondaryButton {
    background: #ffffff; color: #34435f; border: 1px solid #dbe2ee;
    border-radius: 10px; padding: 9px 15px; font-weight: 600;
}
QPushButton#secondaryButton:hover { border-color: #315be8; color: #315be8; background: #f7f9ff; }
QPushButton#dangerButton {
    background: #fff4f4; color: #d34b58; border: 1px solid #ffdadd;
    border-radius: 10px; padding: 9px 15px; font-weight: 600;
}
QPushButton#dangerButton:hover { background: #ffe9eb; }
QLineEdit, QComboBox {
    background: #ffffff; color: #26334c; border: 1px solid #dce3ef;
    border-radius: 10px; padding: 9px 12px; selection-background-color: #315be8;
}
QLineEdit:focus, QComboBox:focus { border: 1px solid #315be8; }
QComboBox::drop-down { border: none; width: 28px; }
QTableWidget {
    background: #ffffff; alternate-background-color: #f8faff; border: 1px solid #e4e9f2;
    border-radius: 14px; gridline-color: transparent; outline: none;
}
QTableWidget::item { padding: 10px; border-bottom: 1px solid #edf0f6; }
QTableWidget::item:selected { background: #e9efff; color: #243f9a; }
QHeaderView::section {
    background: #f7f9fd; color: #738098; border: none; border-bottom: 1px solid #e4e9f2;
    padding: 11px; font-weight: 700;
}
QCheckBox { color: #526079; spacing: 8px; }
QCheckBox::indicator { width: 17px; height: 17px; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #ccd4e3; border-radius: 4px; min-height: 28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QLabel#emptyIcon {
    background: #e9f9f4; color: #28a982; border-radius: 28px;
    min-width: 56px; min-height: 56px; max-width: 56px; max-height: 56px;
    font-size: 21px; font-weight: 800;
}
QLabel#emptyTitle { color: #2c3951; font-size: 17px; font-weight: 700; }
QLabel#emptyText { color: #8490a5; font-size: 12px; }
QLabel#resultLabel { color: #17233b; font-size: 22px; font-weight: 800; }
QLabel#historyName { color: #27344c; font-weight: 700; }
QLabel#historyTime { color: #8b96aa; font-size: 11px; }
QLabel#historyStatus { background: #eef2f8; color: #66738a; border-radius: 8px; padding: 4px 8px; }
QLabel#historyStatus[status="到课"] { background: #e5f8f1; color: #198565; }
QLabel#historyStatus[status="迟到"] { background: #fff6db; color: #a77408; }
QLabel#historyStatus[status="请假"] { background: #eaf0ff; color: #315be8; }
QLabel#historyStatus[status="缺席"] { background: #ffebed; color: #c43f4b; }
QPushButton#statusButton {
    background: #ffffff; color: #506078; border: 1px solid #dce3ef;
    border-radius: 9px; padding: 8px 12px; font-weight: 600;
}
QPushButton#statusButton:hover { border-color: #315be8; color: #315be8; }
QPushButton#statusButton:disabled { color: #acb5c4; background: #f6f8fb; }
QListWidget#overviewList { border: none; background: transparent; outline: none; }
QListWidget#overviewList::item {
    background: #ffffff; border: 1px solid #e4e9f2; border-radius: 12px;
    padding: 16px; margin: 4px 0; color: #29364e;
}
QListWidget#overviewList::item:hover { border-color: #9eb3f5; background: #fbfcff; }
QDialog { background: #f6f8fc; }
QLabel#dialogTitle { font-size: 20px; font-weight: 800; color: #17233b; }
QLabel#reviewSummary { color: #26334c; font-size: 14px; font-weight: 700; }
QLabel#reviewDetection {
    background: #eef3ff; color: #52658a; border: 1px solid #dce5ff;
    border-radius: 9px; padding: 9px 12px;
}
QTableWidget#importReviewTable { border-radius: 12px; }
QListWidget#importPreview { background: #ffffff; border: 1px solid #dfe5ef; border-radius: 12px; padding: 6px; }
QListWidget#importPreview::item { padding: 10px; border-bottom: 1px solid #eef1f6; }
QStatusBar { background: #ffffff; color: #526079; border-top: 1px solid #e6eaf1; }
"""
