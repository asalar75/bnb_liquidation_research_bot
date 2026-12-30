"""Account details page - detailed view of a single account."""
import logging

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout, QPushButton
)
from PySide6.QtCore import Qt

logger = logging.getLogger("rasadbin.account_details")


class AccountDetailsPage(QWidget):
    """Page showing detailed information about a selected account."""

    def __init__(self):
        super().__init__()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("جزئیات حساب")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #cdd6f4; padding-bottom: 10px;")
        layout.addWidget(title)

        # Details card
        card = QFrame()
        card.setObjectName("statusCard")
        card.setFixedHeight(300)
        gl = QGridLayout(card)
        gl.setContentsMargins(20, 20, 20, 20)
        gl.setSpacing(16)

        self.field_addr = self._make_field(gl, "آدرس کامل", 0, 0)
        self.field_hf = self._make_field(gl, "Health Factor", 0, 1)
        self.field_deposit = self._make_field(gl, "وثیقه (دلار)", 1, 0)
        self.field_borrow = self._make_field(gl, "بدهی (دلار)", 1, 1)
        self.field_status = self._make_field(gl, "وضعیت حساب", 2, 0)
        self.field_block = self._make_field(gl, "آخرین بلوک اعتبارسنجی", 2, 1)
        self.field_time = self._make_field(gl, "زمان اعتبارسنجی", 3, 0)

        layout.addWidget(card)

        # HF History placeholder
        hist_label = QLabel("تاریخچه تغییرات Health Factor")
        hist_label.setStyleSheet("color: #a6adc8; font-weight: bold; margin-top: 20px;")
        layout.addWidget(hist_label)

        self.hist_area = QLabel("هیچ داده تاریخی موجود نیست.")
        self.hist_area.setStyleSheet("color: #6c7086; padding: 20px;")
        self.hist_area.setWordWrap(True)
        layout.addWidget(self.hist_area)

        layout.addStretch()

    def _make_field(self, grid, label_text, row, col):
        lb = QLabel(label_text)
        lb.setStyleSheet("font-size: 12px; color: #a6adc8;")
        val = QLabel("-")
        val.setObjectName("statusValue")
        val.setStyleSheet("font-size: 16px; font-weight: bold; color: #cdd6f4;")
        grid.addWidget(lb, row, col * 2)
        grid.addWidget(val, row, col * 2 + 1)
        return val

    def set_account(self, data: dict):
        """Set account data to display."""
        self.field_addr.setText(data.get("address", "-"))
        self.field_hf.setText(str(data.get("health_factor", "-")))
        self.field_deposit.setText(str(data.get("deposited_usd", "-")))
        self.field_borrow.setText(str(data.get("borrowed_usd", "-")))
        self.field_status.setText(str(data.get("status", "-")))
        self.field_block.setText(str(data.get("block_number", "-")))
        self.field_time.setText(str(data.get("timestamp", "-")))
