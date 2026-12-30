"""Application styles - dark mode professional theme with RTL support."""
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase

# Persian font name for Windows
PERSIAN_FONT = "Tahoma"

DARK_STYLESHEET = """
QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: 'Tahoma', 'Segoe UI', sans-serif;
    font-size: 13px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
}

QMainWindow {
    background-color: #1e1e2e;
}

QFrame {
    background-color: #1e1e2e;
    border: none;
}

QPushButton {
    background-color: #45475a;
    color: #cdd6f4;
    border: 1px solid #585b70;
    border-radius: 6px;
    padding: 8px 16px;
    min-height: 36px;
}

QPushButton:hover {
    background-color: #585b70;
    border-color: #7c7f93;
}

QPushButton:pressed {
    background-color: #313244;
}

QPushButton:checked {
    background-color: #89b4fa;
    color: #1e1e2e;
    border-color: #89b4fa;
}

QPushButton:disabled {
    background-color: #313244;
    color: #6c7086;
    border-color: #313244;
}

QPushButton#primaryButton {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: none;
    font-weight: bold;
}

QPushButton#primaryButton:hover {
    background-color: #b4befe;
}

QPushButton#dangerButton {
    background-color: #f38ba8;
    color: #1e1e2e;
    border: none;
}

QPushButton#dangerButton:hover {
    background-color: #fba8b6;
}

QPushButton#sidebarButton {
    text-align: left;
    padding: 12px 20px;
    border: none;
    border-radius: 0;
    font-size: 14px;
}

QPushButton#sidebarButton:checked {
    background-color: #45475a;
    border-left: 4px solid #89b4fa;
    color: #89b4fa;
}

QPushButton#sidebarButton:hover {
    background-color: #313244;
}

QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
    selection-background-color: #89b4fa;
}

QLineEdit:focus, QTextEdit:focus {
    border-color: #89b4fa;
}

QTableWidget {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    gridline-color: #45475a;
    selection-background-color: #45475a;
}

QTableWidget::item {
    padding: 8px;
    border-bottom: 1px solid #45475a;
}

QTableWidget::item:selected {
    background-color: #45475a;
    color: #cdd6f4;
}

QHeaderView::section {
    background-color: #1e1e2e;
    color: #a6adc8;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #45475a;
    font-weight: bold;
}

QComboBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
}

QComboBox::drop-down {
    border: none;
}

QComboBox QAbstractItemView {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    selection-background-color: #89b4fa;
}

QSpinBox, QDoubleSpinBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
}

QProgressBar {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    text-align: center;
    height: 20px;
}

QProgressBar::chunk {
    background-color: #89b4fa;
    border-radius: 6px;
}

QTabWidget::pane {
    border: 1px solid #45475a;
    background-color: #313244;
}

QTabBar::tab {
    background-color: #1e1e2e;
    color: #a6adc8;
    padding: 10px 20px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background-color: #313244;
    color: #cdd6f4;
    border-bottom: 2px solid #89b4fa;
}

QTabBar::tab:hover {
    background-color: #313244;
    color: #cdd6f4;
}

QGroupBox {
    border: 1px solid #45475a;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 12px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #a6adc8;
}

QLabel {
    color: #cdd6f4;
}

QLabel#statusLabel {
    font-size: 12px;
    color: #a6adc8;
}

QScrollBar:vertical {
    background-color: #1e1e2e;
    width: 12px;
    border: none;
    margin: 0;
}

QScrollBar::handle:vertical {
    background-color: #45475a;
    border-radius: 6px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #585b70;
}

QScrollBar:horizontal {
    background-color: #1e1e2e;
    height: 12px;
    border: none;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background-color: #45475a;
    border-radius: 6px;
    min-width: 20px;
}

QToolTip {
    background-color: #45475a;
    color: #cdd6f4;
    border: 1px solid #585b70;
    border-radius: 4px;
    padding: 4px;
}

#statusCard {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 8px;
    padding: 16px;
}

#statusValue {
    font-size: 24px;
    font-weight: bold;
    color: #89b4fa;
}

#statusLabel2 {
    font-size: 13px;
    color: #a6adc8;
}

#statusConnected {
    color: #a6e3a1;
}

#statusDisconnected {
    color: #f38ba8;
}

#statusWarning {
    color: #fab387;
}
"""

LIGHT_STYLESHEET = """
QWidget {
    background-color: #f5f5f5;
    color: #333333;
    font-family: 'Tahoma', 'Segoe UI', sans-serif;
    font-size: 13px;
}

QMainWindow {
    background-color: #f5f5f5;
}

QPushButton {
    background-color: #e0e0e0;
    color: #333333;
    border: 1px solid #bdbdbd;
    border-radius: 6px;
    padding: 8px 16px;
    min-height: 36px;
}

QPushButton:hover {
    background-color: #d0d0d0;
}

QPushButton:checked {
    background-color: #2196f3;
    color: #ffffff;
}

QPushButton#primaryButton {
    background-color: #2196f3;
    color: #ffffff;
    border: none;
    font-weight: bold;
}

QPushButton#dangerButton {
    background-color: #f44336;
    color: #ffffff;
    border: none;
}

QPushButton#sidebarButton {
    text-align: left;
    padding: 12px 20px;
    border: none;
    border-radius: 0;
    font-size: 14px;
}

QPushButton#sidebarButton:checked {
    background-color: #e3f2fd;
    border-left: 4px solid #2196f3;
    color: #2196f3;
}

QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #bdbdbd;
    border-radius: 6px;
    padding: 6px 10px;
}

QLineEdit:focus, QTextEdit:focus {
    border-color: #2196f3;
}

QTableWidget {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #bdbdbd;
    border-radius: 6px;
    gridline-color: #e0e0e0;
    selection-background-color: #e3f2fd;
}

QTableWidget::item {
    padding: 8px;
    border-bottom: 1px solid #e0e0e0;
}

QHeaderView::section {
    background-color: #f5f5f5;
    color: #666666;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #e0e0e0;
    font-weight: bold;
}

QComboBox {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #bdbdbd;
    border-radius: 6px;
    padding: 6px 10px;
}

QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #bdbdbd;
    selection-background-color: #e3f2fd;
}

QProgressBar {
    background-color: #e0e0e0;
    color: #333333;
    border: 1px solid #bdbdbd;
    border-radius: 6px;
    text-align: center;
    height: 20px;
}

QProgressBar::chunk {
    background-color: #2196f3;
    border-radius: 6px;
}

QTabWidget::pane {
    border: 1px solid #bdbdbd;
    background-color: #ffffff;
}

QTabBar::tab {
    background-color: #e0e0e0;
    color: #666666;
    padding: 10px 20px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background-color: #ffffff;
    color: #2196f3;
    border-bottom: 2px solid #2196f3;
}

QGroupBox {
    border: 1px solid #bdbdbd;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 12px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #666666;
}

QLabel {
    color: #333333;
}

QLabel#statusLabel2 {
    font-size: 13px;
    color: #666666;
}

#statusCard {
    background-color: #ffffff;
    border: 1px solid #bdbdbd;
    border-radius: 8px;
    padding: 16px;
}

#statusValue {
    font-size: 24px;
    font-weight: bold;
    color: #2196f3;
}

#statusConnected {
    color: #4caf50;
}

#statusDisconnected {
    color: #f44336;
}

#statusWarning {
    color: #ff9800;
}
"""


def apply_stylesheet(app: QApplication, dark_mode: bool = True):
    """Apply the appropriate stylesheet to the application."""
    stylesheet = DARK_STYLESHEET if dark_mode else LIGHT_STYLESHEET
    app.setStyleSheet(stylesheet)
    # Set Persian font
    font_id = QFontDatabase.addApplicationFont(":/fonts/Tahoma.ttf")
    # Fallback font
    app.setFont(QFontDatabase.systemFont(QFontDatabase.GeneralFont))


def setup_rtl(app: QApplication):
    """Set up Right-to-Left layout direction."""
    app.setLayoutDirection(Qt.RightToLeft)
