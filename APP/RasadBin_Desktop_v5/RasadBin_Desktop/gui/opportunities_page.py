"""Opportunities page - liquidation opportunities table."""
import logging

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QComboBox, QLabel, QHeaderView, QMessageBox, QFileDialog
)
from PySide6.QtCore import Qt

from decimal import Decimal

logger = logging.getLogger("rasadbin.opportunities_page")


class OpportunitiesPage(QWidget):
    """Page showing liquidation opportunities in a table."""

    def __init__(self):
        super().__init__()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("فرصت‌های لیکوییدیشن")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #cdd6f4; padding-bottom: 10px;")
        layout.addWidget(title)

        # Filter and search bar
        filter_layout = QHBoxLayout()

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("جستجوی آدرس حساب...")
        self.search_edit.textChanged.connect(self._filter_table)
        filter_layout.addWidget(self.search_edit)

        self.status_filter = QComboBox()
        self.status_filter.addItems(["همه", "خطرناک", "نزدیک به لیکوییدیشن", "سالم"])
        self.status_filter.currentTextChanged.connect(self._filter_table)
        filter_layout.addWidget(self.status_filter)

        self.copy_btn = QPushButton("کپی آدرس انتخاب‌شده")
        self.copy_btn.clicked.connect(self._copy_address)
        filter_layout.addWidget(self.copy_btn)

        self.export_btn = QPushButton("خروجی CSV")
        self.export_btn.clicked.connect(self._export_csv)
        filter_layout.addWidget(self.export_btn)

        layout.addLayout(filter_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "آدرس حساب",
            "Health Factor",
            "وثیقه (دلار)",
            "بدهی (دلار)",
            "آستانه لیکوییدیشن",
            "بلوک بررسی",
            "وضعیت",
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table)

        # Empty state label
        self.empty_label = QLabel("هیچ داده‌ای یافت نشد.")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet("color: #6c7086; padding: 40px;")
        self.empty_label.hide()
        layout.addWidget(self.empty_label)

        layout.addStretch()

    def refresh(self):
        """Refresh the opportunities table."""
        self._load_data()

    def _load_data(self):
        """Load opportunities into the table."""
        self.table.setRowCount(0)
        # Mock data - in production, load from database
        self.empty_label.show()
        self.table.hide()

    def _filter_table(self):
        """Filter table rows based on search and status."""
        search_text = self.search_edit.text().lower()
        status_filter = self.status_filter.currentText()

        for row in range(self.table.rowCount()):
            show_row = True
            address_item = self.table.item(row, 0)
            status_item = self.table.item(row, 6)

            if address_item and search_text:
                if search_text not in address_item.text().lower():
                    show_row = False

            if status_item and status_filter != "همه":
                if status_item.text() != status_filter:
                    show_row = False

            self.table.setRowHidden(row, not show_row)

    def _copy_address(self):
        """Copy selected address to clipboard."""
        from PySide6.QtWidgets import QApplication
        row = self.table.currentRow()
        if row >= 0:
            item = self.table.item(row, 0)
            if item:
                QApplication.instance().clipboard().setText(item.text())

    def _export_csv(self):
        """Export table data to CSV."""
        import csv
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره CSV", "opportunities.csv", "CSV Files (*.csv)"
        )
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                headers = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
                writer.writerow(headers)
                for row in range(self.table.rowCount()):
                    if not self.table.isRowHidden(row):
                        row_data = []
                        for col in range(self.table.columnCount()):
                            item = self.table.item(row, col)
                            row_data.append(item.text() if item else "")
                        writer.writerow(row_data)
