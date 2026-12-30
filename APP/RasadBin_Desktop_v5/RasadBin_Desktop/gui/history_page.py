"""Scan history page - view and manage previous scans."""
import logging
import csv
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QHeaderView, QMessageBox, QFileDialog
)
from PySide6.QtCore import Qt

from database.repository import Repository

logger = logging.getLogger("rasadbin.history_page")


class HistoryPage(QWidget):
    """Page showing scan history and allowing management of past scans."""

    def __init__(self):
        super().__init__()
        self.repo = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("تاریخچه اسکن‌ها")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #cdd6f4; padding-bottom: 10px;")
        layout.addWidget(title)

        # Toolbar
        toolbar = QHBoxLayout()
        self.refresh_btn = QPushButton("بروزرسانی")
        self.refresh_btn.setObjectName("primaryButton")
        self.refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(self.refresh_btn)

        self.export_btn = QPushButton("خروجی CSV")
        self.export_btn.clicked.connect(self._export_csv)
        toolbar.addWidget(self.export_btn)

        self.delete_btn = QPushButton("حذف گزارش‌های قدیمی")
        self.delete_btn.setObjectName("dangerButton")
        self.delete_btn.clicked.connect(self._delete_old)
        toolbar.addWidget(self.delete_btn)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "شناسه اسکن",
            "블록 شماره",  # will be replaced with Persian below
            "تاریخ",
            "تعداد حساب‌ها",
            "فرصت‌های شناسایی‌شده",
            "وضعیت",
            "مدت زمان",
        ])
        # Fix header - Persian for block number
        self.table.horizontalHeaderItem(1).setText("شماره بلوک")
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table)

        self.empty_label = QLabel("هیچ اسکن cứuمцени یافت نشد.")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet("color: #6c7086; padding: 40px;")
        self.empty_label.hide()
        layout.addWidget(self.empty_label)

        layout.addStretch()

    def refresh(self):
        """Refresh the history table."""
        self.table.setRowCount(0)
        if self.repo:
            entries = self.repo.get_scan_history()
            self._populate_table(entries)
        else:
            self.empty_label.show()
            self.table.hide()

    def _populate_table(self, entries):
        """Populate the table with history entries."""
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            self.table.setItem(row, 0, QTableWidgetItem(entry.scan_id))
            self.table.setItem(row, 1, QTableWidgetItem(str(entry.block_number)))
            ts = datetime.fromtimestamp(entry.timestamp).strftime("%Y/%m/%d %H:%M") if entry.timestamp else "-"
            self.table.setItem(row, 2, QTableWidgetItem(ts))
            self.table.setItem(row, 3, QTableWidgetItem(str(entry.total_accounts)))
            self.table.setItem(row, 4, QTableWidgetItem(str(entry.opportunities_found)))
            status_item = QTableWidgetItem(entry.status)
            if entry.status == "complete":
                status_item.setStyleSheet("color: #a6e3a1;")
            elif entry.status == "partial":
                status_item.setStyleSheet("color: #fab387;")
            else:
                status_item.setStyleSheet("color: #f38ba8;")
            self.table.setItem(row, 5, status_item)
            self.table.setItem(row, 6, QTableWidgetItem(f"{entry.duration:.1f} ثانیه"))

        if entries:
            self.empty_label.hide()
            self.table.show()
        else:
            self.empty_label.show()
            self.table.hide()

    def _export_csv(self):
        """Export history to CSV."""
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره CSV", "scan_history.csv", "CSV Files (*.csv)"
        )
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                headers = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
                writer.writerow(headers)
                for row in range(self.table.rowCount()):
                    row_data = []
                    for col in range(self.table.columnCount()):
                        item = self.table.item(row, col)
                        row_data.append(item.text() if item else "")
                    writer.writerow(row_data)

    def _delete_old(self):
        """Delete old scan reports with user confirmation."""
        reply = QMessageBox.question(
            self, "تأیید حذف",
            "آیا مطمئن هستید که می‌خواهید گزارش‌های قدیمی را حذف کنید؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            # Implementation would delete old scans
            self.refresh()
