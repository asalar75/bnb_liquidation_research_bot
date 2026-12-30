"""Scanner page - run account scans with progress tracking."""
import logging
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QProgressBar, QTextEdit, QFrame
)
from PySide6.QtCore import Qt, QTimer

from core.scanner_adapter import ScannerAdapter
from workers.scan_worker import ScanWorker
from database.repository import Repository

logger = logging.getLogger("rasadbin.scanner_page")


class ScannerPage(QWidget):
    """Page for scanning Aave accounts."""

    def __init__(self):
        super().__init__()
        self.worker = None
        self.adapter = ScannerAdapter()
        self.repo = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("اسکن حساب‌ها")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #cdd6f4; padding-bottom: 10px;")
        layout.addWidget(title)

        # Control buttons
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("شروع اسکن")
        self.start_btn.setObjectName("primaryButton")
        self.start_btn.clicked.connect(self.start_scan)

        self.stop_btn = QPushButton("توقف امن")
        self.stop_btn.setObjectName("dangerButton")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_scan)

        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Progress section
        prog_frame = QFrame()
        prog_frame.setObjectName("statusCard")
        prog_layout = QVBoxLayout(prog_frame)
        prog_layout.setContentsMargins(16, 12, 16, 12)

        self.progress_label = QLabel("آماده برای اسکن")
        self.demo_label = QLabel("")
        self.demo_label.setStyleSheet("color: #fab387; font-weight: bold; padding: 5px;")
        prog_layout.addWidget(self.demo_label)
        self.progress_label.setStyleSheet("color: #a6adc8;")
        prog_layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        prog_layout.addWidget(self.progress_bar)

        # Stats grid
        stats_grid = QGridLayout()
        stats_grid.setSpacing(12)

        self.stat_checked = self._make_stat("حساب‌های بررسی‌شده", "0")
        self.stat_errors = self._make_stat("خطاها", "0")
        self.stat_retries = self._make_stat("Retryها", "0")
        self.stat_block = self._make_stat("بلوک مورد استفاده", "0")

        stats_grid.addWidget(self.stat_checked[0], 0, 0)
        stats_grid.addWidget(self.stat_errors[0], 0, 1)
        stats_grid.addWidget(self.stat_retries[0], 1, 0)
        stats_grid.addWidget(self.stat_block[0], 1, 1)

        prog_layout.addLayout(stats_grid)
        layout.addWidget(prog_frame)

        # Log area
        log_label = QLabel("پیام‌های اجرایی")
        log_label.setStyleSheet("color: #a6adc8; font-weight: bold;")
        layout.addWidget(log_label)

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setMinimumHeight(200)
        layout.addWidget(self.log_area)

        layout.addStretch()

    def _make_stat(self, label: str, value: str):
        frame = QFrame()
        frame.setObjectName("statusCard")
        frame.setFixedHeight(80)
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(12, 8, 12, 8)
        lb = QLabel(label)
        lb.setStyleSheet("font-size: 12px; color: #a6adc8;")
        vl = QLabel(value)
        vl.setObjectName("statusValue")
        vl.setStyleSheet("font-size: 18px; font-weight: bold; color: #89b4fa;")
        fl.addWidget(lb)
        fl.addWidget(vl)
        return frame, vl

    def start_scan(self):
        """Start the scan worker."""
        if self.worker and self.worker.isRunning():
            self.log("اسکن قبلاً در حال اجرا است.")
            return

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.progress_label.setText("در حال اسکن...")

        self.worker = ScanWorker(
            adapter=self.adapter,
            max_accounts=1000,
            retry_count=3,
            timeout=30,
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.log.connect(self.log)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def stop_scan(self):
        """Request a safe stop of the scan."""
        if self.worker:
            self.worker.stop()
            self.stop_btn.setEnabled(False)
            self.log("توقف امن درخواست شد...")

    def _on_progress(self, current: int, total: int, message: str):
        self.progress_bar.setValue(int(current / max(total, 1) * 100))
        self.progress_label.setText(message)
        self._update_stat(self.stat_checked[1], str(current))

    def _on_finished(self, result):
        """Handle scan completion."""
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setValue(100)

        status_text = {
            "complete": "کامل",
            "partial": "ناقص (PARTIAL)",
            "error": "خطا",
        }.get(result.status, result.status)

        self.progress_label.setText(f"اسکنpleted - وضعیت: {status_text}")
        self.log(f"اسکنpleted. حساب‌ها: {result.total_accounts}, خطرناک: {result.risky_accounts}, خطاها: {len(result.errors)}")

        # Save to database if repo available
        if self.repo:
            self.repo.save_scan(result)

    def _on_error(self, error_msg: str):
        """Handle scan error."""
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_label.setText("خطا در اسکن")
        self.log(f"خطا: {error_msg}")

    def log(self, message: str):
        """Add a message to the log area."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_area.append(f"[{timestamp}] {message}")

    def _update_stat(self, label: QLabel, value: str):
        label.setText(value)
