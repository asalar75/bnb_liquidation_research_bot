"""Main application window with sidebar and content area."""
import logging

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QFrame, QStackedWidget
)
from PySide6.QtCore import Qt, QSize

from gui.dashboard import DashboardPage
from gui.scanner_page import ScannerPage
from gui.opportunities_page import OpportunitiesPage
from gui.account_details import AccountDetailsPage
from gui.profitability_page import ProfitabilityPage
from gui.history_page import HistoryPage
from gui.settings_page import SettingsPage
from gui.styles import DARK_STYLESHEET, LIGHT_STYLESHEET

logger = logging.getLogger("rasadbin.main_window")


class MainWindow(QMainWindow):
    """Main window with sidebar navigation and page stack."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("RasadBin Desktop - پایش حساب‌های Aave V3 روی BNB Chain")
        self.resize(1200, 800)
        self.setMinimumSize(1000, 700)

        self.dark_mode = True
        self._current_page = None

        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(240)
        sidebar.setObjectName("sidebar")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        sidebar_layout.setSpacing(8)

        # App title
        title = QLabel("RasadBin Desktop")
        title.setObjectName("appTitle")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89b4fa; padding: 10px;")
        sidebar_layout.addWidget(title)

        version = QLabel("نسخه 1.0.0")
        version.setAlignment(Qt.AlignCenter)
        version.setStyleSheet("font-size: 11px; color: #6c7086; padding-bottom: 20px;")
        sidebar_layout.addWidget(version)

        # Navigation buttons
        self.nav_buttons = []
        nav_items = [
            ("داشبورد", "dashboard", self._show_dashboard),
            ("اسکن حساب‌ها", "scanner", self._show_scanner),
            ("فرصت‌های لیکوییدیشن", "opportunities", self._show_opportunities),
            ("جزئیات حساب", "account", self._show_account_details),
            ("تحلیل سودآوری", "profitability", self._show_profitability),
            ("تاریخچه اسکن‌ها", "history", self._show_history),
            ("تنظیمات", "settings", self._show_settings),
        ]

        for label, key, handler in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("sidebarButton")
            btn.setCheckable(True)
            btn.clicked.connect(handler)
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append((btn, key, handler))

        sidebar_layout.addStretch()

        # Dark mode toggle
        self.theme_btn = QPushButton("تغییر تم (تاریک/روشن)")
        self.theme_btn.setObjectName("themeButton")
        self.theme_btn.clicked.connect(self._toggle_theme)
        sidebar_layout.addWidget(self.theme_btn)

        # Content area
        self.stack = QStackedWidget()

        # Create pages
        self.pages = {}
        self.pages["dashboard"] = DashboardPage()
        self.pages["scanner"] = ScannerPage()
        self.pages["opportunities"] = OpportunitiesPage()
        self.pages["account"] = AccountDetailsPage()
        self.pages["profitability"] = ProfitabilityPage()
        self.pages["history"] = HistoryPage()
        self.pages["settings"] = SettingsPage()

        for page in self.pages.values():
            self.stack.addWidget(page)

        layout.addWidget(sidebar)
        layout.addWidget(self.stack)

        # Show dashboard by default
        self._show_dashboard()

    def _apply_styles(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        stylesheet = DARK_STYLESHEET if self.dark_mode else LIGHT_STYLESHEET
        app.setStyleSheet(stylesheet)
        app.setLayoutDirection(Qt.RightToLeft)

    def _toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self._apply_styles()

    def _set_active_nav(self, key: str):
        for btn, k, _ in self.nav_buttons:
            btn.setChecked(k == key)

    def _show_dashboard(self):
        self._set_active_nav("dashboard")
        self.stack.setCurrentWidget(self.pages["dashboard"])
        self.pages["dashboard"].refresh()

    def _show_scanner(self):
        self._set_active_nav("scanner")
        self.stack.setCurrentWidget(self.pages["scanner"])

    def _show_opportunities(self):
        self._set_active_nav("opportunities")
        self.stack.setCurrentWidget(self.pages["opportunities"])
        self.pages["opportunities"].refresh()

    def _show_account_details(self):
        self._set_active_nav("account")
        self.stack.setCurrentWidget(self.pages["account"])

    def _show_profitability(self):
        self._set_active_nav("profitability")
        self.stack.setCurrentWidget(self.pages["profitability"])

    def _show_history(self):
        self._set_active_nav("history")
        self.stack.setCurrentWidget(self.pages["history"])
        self.pages["history"].refresh()

    def _show_settings(self):
        self._set_active_nav("settings")
        self.stack.setCurrentWidget(self.pages["settings"])

    def run(self):
        """Start the application event loop."""
        self.show()
