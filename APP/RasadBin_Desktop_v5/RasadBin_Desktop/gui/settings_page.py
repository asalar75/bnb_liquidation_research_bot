"""Settings page - application configuration."""
import logging

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFrame,
    QPushButton, QLineEdit, QSpinBox, QDoubleSpinBox, QCheckBox, QMessageBox
)
from PySide6.QtCore import Qt

from config.settings import Settings, DEFAULT_SETTINGS

logger = logging.getLogger("rasadbin.settings_page")


class SettingsPage(QWidget):
    """Page for configuring application settings."""

    def __init__(self):
        super().__init__()
        self.settings = Settings()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("تنظیمات")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #cdd6f4; padding-bottom: 10px;")
        layout.addWidget(title)

        # Security warning
        warn = QLabel("🔑 کلیدهای API و URLهای حساس در Credential Manager ویندوز ذخیره می‌شوند و نه در فایل کد.")
        warn.setStyleSheet("color: #a6e3a1; padding: 10px; background-color: #313244; border-radius: 6px; border: 1px solid #45475a;")
        warn.setWordWrap(True)
        layout.addWidget(warn)

        # Form
        form = QFrame()
        form.setObjectName("statusCard")
        fl = QGridLayout(form)
        fl.setContentsMargins(20, 20, 20, 20)
        fl.setSpacing(12)

        # RPC URL
        fl.addWidget(QLabel("URL RPC:"), 0, 0)
        self.rpc_edit = QLineEdit()
        self.rpc_edit.setPlaceholderText("https://bsc-dataseed.binance.org")
        fl.addWidget(self.rpc_edit, 0, 1, 1, 2)

        # Graph API Key
        fl.addWidget(QLabel("کلید API The Graph:"), 1, 0)
        self.graph_edit = QLineEdit()
        self.graph_edit.setEchoMode(QLineEdit.Password)
        self.graph_edit.setPlaceholderText("ذخیره امن در Credential Manager")
        fl.addWidget(self.graph_edit, 1, 1, 1, 2)

        # Max accounts
        fl.addWidget(QLabel("حداکثر حساب‌ها:"), 2, 0)
        self.max_accounts = QSpinBox()
        self.max_accounts.setRange(1, 100000)
        self.max_accounts.setValue(1000)
        fl.addWidget(self.max_accounts, 2, 1)

        # Max positions
        fl.addWidget(QLabel("حداکثر پوزیشن‌ها:"), 3, 0)
        self.max_positions = QSpinBox()
        self.max_positions.setRange(1, 100000)
        self.max_positions.setValue(500)
        fl.addWidget(self.max_positions, 3, 1)

        # Retry count
        fl.addWidget(QLabel("تعداد Retry:"), 4, 0)
        self.retry_count = QSpinBox()
        self.retry_count.setRange(1, 10)
        self.retry_count.setValue(3)
        fl.addWidget(self.retry_count, 4, 1)

        # Timeout
        fl.addWidget(QLabel("Timeout (ثانیه):"), 5, 0)
        self.timeout = QSpinBox()
        self.timeout.setRange(5, 120)
        self.timeout.setValue(30)
        fl.addWidget(self.timeout, 5, 1)

        # HF threshold
        fl.addWidget(QLabel("آستانه Health Factor:"), 6, 0)
        self.hf_threshold = QDoubleSpinBox()
        self.hf_threshold.setRange(0.1, 10.0)
        self.hf_threshold.setDecimals(2)
        self.hf_threshold.setValue(1.0)
        fl.addWidget(self.hf_threshold, 6, 1)

        # Min profit
        fl.addWidget(QLabel("حداقل سود تخمینی (دلار):"), 7, 0)
        self.min_profit = QDoubleSpinBox()
        self.min_profit.setRange(0, 100000)
        self.min_profit.setValue(5.0)
        fl.addWidget(self.min_profit, 7, 1)

        # Dark mode
        self.dark_mode_cb = QCheckBox("حالت تیره (Dark Mode)")
        self.dark_mode_cb.setChecked(True)
        fl.addWidget(self.dark_mode_cb, 8, 0, 1, 3)

        layout.addWidget(form)

        # Save button
        save_btn = QPushButton("ذخیره تنظیمات")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._save_settings)
        layout.addWidget(save_btn)

        layout.addStretch()

    def _save_settings(self):
        """Save settings securely."""
        # Save non-sensitive to settings object
        self.settings.rpc_url = self.rpc_edit.text()
        self.settings.max_accounts = self.max_accounts.value()
        self.settings.max_positions = self.max_positions.value()
        self.settings.retry_count = self.retry_count.value()
        self.settings.timeout_seconds = self.timeout.value()
        self.settings.health_factor_threshold = self.hf_threshold.value()
        self.settings.min_profit_usd = self.min_profit.value()
        self.settings.dark_mode = self.dark_mode_cb.isChecked()
        self.settings.main_project_path = ""  # No path config from GUI

        # Save sensitive via Credential Manager
        ok = self.settings.save_sensitive(
            rpc_url=self.rpc_edit.text(),
            graph_api_key=self.graph_edit.text(),
        )

        # Show result to user
        if ok:
            QMessageBox.information(self, "ذخیره شد", "تنظیمات با موفقیت ذخیره شد.")
        else:
            # Try to load sensitive back to show error
            self.settings.load_sensitive()
            # Check if anything was actually persisted
            has_rpc = bool(self.settings.rpc_url)
            has_key = bool(self.settings.graph_api_key)
            if not has_rpc and not has_key:
                QMessageBox.warning(self, "ذخیره ناموفق", "تنظیمات حساس ذخیره نشد. مطمئن شوید سیستم آپدیت است یا از حالت اعتبارسنجی خارج شوید.")
            elif not has_rpc:
                QMessageBox.warning(self, "ذخیره ناموفق", "آدرس RPC ذخیره نشد.")
            elif not has_key:
                QMessageBox.warning(self, "ذخیره ناموفق", "کلید API ذخیره نشد.")
            else:
                QMessageBox.warning(self, "ذخیره ناموفق", "خطا در ذخیره تنظیمات.")

        # Reload settings to reflect state
        self.settings.load(str(Path(".") / "config"))

    def load_settings_from_disk(self):
        """Load saved settings from disk when program starts."""
        loaded = Settings.load(str(Path(".") / "config"))
        # Apply non-sensitive values
        self.rpc_edit.setText(loaded.rpc_url if loaded.rpc_url else "")
        self.graph_edit.setText(loaded.graph_api_key if loaded.graph_api_key else "")
        self.max_accounts.setValue(loaded.max_accounts)
        self.max_positions.setValue(loaded.max_positions)
        self.retry_count.setValue(loaded.retry_count)
        self.timeout.setValue(loaded.timeout_seconds)
        self.hf_threshold.setValue(loaded.health_factor_threshold)
        self.min_profit.setValue(loaded.min_profit_usd)
        self.dark_mode_cb.setChecked(loaded.dark_mode)
        self.main_project_path = loaded.main_project_path
