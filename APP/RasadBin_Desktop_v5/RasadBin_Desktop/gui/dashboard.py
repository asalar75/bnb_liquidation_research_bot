"""Dashboard page - overview of system status and statistics."""
import logging
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QFrame, QPushButton
)
from PySide6.QtCore import Qt

from core.rpc_client import RPCClient
from core.graph_client import GraphClient

logger = logging.getLogger("rasadbin.dashboard")


class StatusCard(QFrame):
    """A single status card showing a metric."""

    def __init__(self, title: str, value: str = "0", status: str = "neutral"):
        super().__init__()
        self.setObjectName("statusCard")
        self.setFixedHeight(120)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        title_label = QLabel(title)
        title_label.setObjectName("statusLabel2")
        title_label.setStyleSheet("font-size: 13px; color: #a6adc8;")
        layout.addWidget(title_label)

        self.value_label = QLabel(value)
        self.value_label.setObjectName("statusValue")
        self.value_label.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {self._status_color(status)};")
        layout.addWidget(self.value_label)

    def _status_color(self, status: str) -> str:
        colors = {
            "connected": "#a6e3a1",
            "disconnected": "#f38ba8",
            "warning": "#fab387",
            "neutral": "#cdd6f4",
        }
        return colors.get(status, "#cdd6f4")

    def set_value(self, value: str, status: str = "neutral"):
        self.value_label.setText(value)
        self.value_label.setStyleSheet(
            f"font-size: 24px; font-weight: bold; color: {self._status_color(status)};"
        )


class DashboardPage(QWidget):
    """Dashboard page showing system status and key metrics."""

    def __init__(self):
        super().__init__()
        self.rpc_client = RPCClient()
        self.graph_client = GraphClient()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("داشبورد")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #cdd6f4; padding-bottom: 10px;")
        layout.addWidget(title)

        # Status cards grid
        grid = QGridLayout()
        grid.setSpacing(16)

        self.card_rpc = StatusCard("وضعیت RPC", "قطع", "disconnected")
        self.card_graph = StatusCard("وضعیت The Graph", "قطع", "disconnected")
        self.card_chain = StatusCard("آخرین بلوک BNB Chain", "0", "neutral")
        self.card_graph_block = StatusCard("آخرین بلوک Graph", "0", "neutral")
        self.card_last_scan = StatusCard("زمان آخرین اسکن", "همراه نشده", "neutral")
        self.card_accounts = StatusCard("تعداد حساب‌های شناسایی‌شده", "0", "neutral")
        self.card_validated = StatusCard("تعداد اعتبارسنجی‌شده", "0", "neutral")
        self.card_hf_low = StatusCard("حساب‌های HF < 1", "0", "warning")
        self.card_near_liq = StatusCard("حساب‌های نزدیک به لیکوییدیشن", "0", "warning")
        self.card_scan_status = StatusCard("وضعیت اسکن", "ناشده", "neutral")

        cards = [
            (self.card_rpc, 0, 0), (self.card_graph, 0, 1),
            (self.card_chain, 0, 2), (self.card_graph_block, 0, 3),
            (self.card_last_scan, 1, 0), (self.card_accounts, 1, 1),
            (self.card_validated, 1, 2), (self.card_hf_low, 1, 3),
            (self.card_near_liq, 2, 0), (self.card_scan_status, 2, 1),
        ]

        for card, row, col in cards:
            grid.addWidget(card, row, col)

        layout.addLayout(grid)

        # Refresh button
        btn_layout = QHBoxLayout()
        self.refresh_btn = QPushButton("بروزرسانی وضعیت")
        self.refresh_btn.setObjectName("primaryButton")
        self.refresh_btn.clicked.connect(self.refresh)
        btn_layout.addWidget(self.refresh_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        layout.addStretch()

    def refresh(self):
        """Refresh dashboard data."""
        # Check RPC
        rpc_connected = self.rpc_client.connect()
        self.card_rpc.set_value(
            "متصل" if rpc_connected else "قطع",
            "connected" if rpc_connected else "disconnected"
        )

        # Check Graph
        graph_connected = self.graph_client.connect()
        self.card_graph.set_value(
            "متصل" if graph_connected else "قطع",
            "connected" if graph_connected else "disconnected"
        )

        # Get block numbers
        if rpc_connected:
            block = self.rpc_client.get_block_number()
            self.card_chain.set_value(str(block) if block else "0", "neutral")
        else:
            self.card_chain.set_value("0", "neutral")

        if graph_connected:
            self.card_graph_block.set_value("0", "neutral")
        else:
            self.card_graph_block.set_value("0", "neutral")

        # Update last scan time
        now = datetime.now().strftime("%H:%M:%S")
        self.card_last_scan.set_value(now, "neutral")
