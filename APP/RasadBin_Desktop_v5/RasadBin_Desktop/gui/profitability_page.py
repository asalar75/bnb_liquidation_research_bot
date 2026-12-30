"""Profitability analysis page."""
import logging

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFrame,
    QPushButton, QDoubleSpinBox, QSpinBox, QMessageBox
)
from PySide6.QtCore import Qt

from core.profitability_adapter import ProfitabilityAdapter

logger = logging.getLogger("rasadbin.profitability_page")


class ProfitabilityPage(QWidget):
    """Page for estimating liquidation profitability."""

    def __init__(self):
        super().__init__()
        self.adapter = ProfitabilityAdapter()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("تحلیل سودآوری لیکوییدیشن")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #cdd6f4; padding-bottom: 10px;")
        layout.addWidget(title)

        # Warning
        warn = QLabel("⚠️ همه مقادیر تخمینی و غیرقطعی هستند. تا زمانی که شبیه‌سازی دقیق تراکنش انجام نشده، نتیجه فرصت سودآوری قطعی تلقی نشود.")
        warn.setStyleSheet("color: #fab387; padding: 10px; background-color: #313244; border-radius: 6px; border: 1px solid #45475a;")
        warn.setWordWrap(True)
        layout.addWidget(warn)

        # Input form
        form = QFrame()
        form.setObjectName("statusCard")
        fl = QGridLayout(form)
        fl.setContentsMargins(20, 20, 20, 20)
        fl.setSpacing(12)

        self.inputs = {}
        fields = [
            ("بدهی (دلار)", "debt_usd", 1000.0),
            ("وثیقه (دلار)", "collateral_usd", 2000.0),
            "مبلغ بازپرداخت فرضی (دلار)", "proposed_repay_usd", 500.0,
            "بازخوانی مدیریت (Close Factor)", "close_factor", 0.5,
            " پاداش لیکوییدیشن", "liquidation_bonus", 0.05,
            "هزینه اجرا (Haircut)", "execution_haircut", 0.01,
            "نرخ هزینه فラッシュ (Flash Fee)", "flash_fee_rate", 0.0005,
            "هزینه گس (دلار)", "gas_usd", 2.0,
            "بUFFER ایمنی (دلار)", "safety_buffer_usd", 5.0,
            "حداقل سود تخمینی (دلار)", "min_profit_usd", 5.0,
        ]

        row = 0
        for i in range(0, len(fields), 3):
            group = fields[i:i+3]
            for j, field_def in enumerate(group):
                if isinstance(field_def, tuple):
                    label, key, default = field_def
                else:
                    label, key, default = field_def, field_def.lower().replace(" ", "_"), 0.0
                lb = QLabel(label)
                sb = QDoubleSpinBox()
                sb.setRange(0, 1_000_000_000)
                sb.setDecimals(6)
                sb.setValue(default)
                sb.setPrefix("")
                fl.addWidget(lb, row, j * 2)
                fl.addWidget(sb, row, j * 2 + 1)
                self.inputs[key] = sb
            row += 1

        layout.addWidget(form)

        # Calculate button
        calc_btn = QPushButton("محاسبه سود تخمینی")
        calc_btn.setObjectName("primaryButton")
        calc_btn.clicked.connect(self._calculate)
        layout.addWidget(calc_btn)

        # Results
        res_label = QLabel("نتیجه تخمینی")
        res_label.setStyleSheet("color: #a6adc8; font-weight: bold; margin-top: 20px;")
        layout.addWidget(res_label)

        self.result_card = QFrame()
        self.result_card.setObjectName("statusCard")
        rl = QGridLayout(self.result_card)
        rl.setContentsMargins(20, 20, 20, 20)
        rl.setSpacing(12)

        self.res_decision = self._make_result_field(rl, "نتیجه بررسی", 0, 0)
        self.res_repay = self._make_result_field(rl, "مبلغ بازپرداخت", 0, 1)
        self.res_seized = self._make_result_field(rl, "وثیقه билиز", 1, 0)
        self.res_fee = self._make_result_field(rl, "هزینه فла什", 1, 1)
        self.res_gas = self._make_result_field(rl, "هزینه گس", 2, 0)
        self.res_buffer = self._make_result_field(rl, "بUFFER ایمنی", 2, 1)
        self.res_net = self._make_result_field(rl, "سود خالص تخمینی", 3, 0)
        self.res_reason = self._make_result_field(rl, "دلیل نتیجه", 3, 1)

        layout.addWidget(self.result_card)

        self.available_label = QLabel("اتصال به تجزیه‌گر سودآوری: ❌ غیرفعال")
        self.available_label.setStyleSheet("color: #f38ba8; margin-top: 10px;")
        layout.addWidget(self.available_label)

        layout.addStretch()

    def _make_result_field(self, grid, label_text, row, col):
        lb = QLabel(label_text)
        lb.setStyleSheet("font-size: 12px; color: #a6adc8;")
        val = QLabel("-")
        val.setObjectName("statusValue")
        val.setStyleSheet("font-size: 16px; font-weight: bold; color: #cdd6f4;")
        grid.addWidget(lb, row, col * 2)
        grid.addWidget(val, row, col * 2 + 1)
        return val

    def _calculate(self):
        """Run profitability estimation."""
        try:
            params = {k: sb.value() for k, sb in self.inputs.items()}
            result = self.adapter.estimate_profitability(
                debt_usd=params["debt_usd"],
                collateral_usd=params["collateral_usd"],
                proposed_repay_usd=params["proposed_repay_usd"],
                close_factor=params["close_factor"],
                liquidation_bonus=params["liquidation_bonus"],
                execution_haircut=params["execution_haircut"],
                flash_fee_rate=params["flash_fee_rate"],
                gas_usd=params["gas_usd"],
                safety_buffer_usd=params["safety_buffer_usd"],
                min_profit_usd=params["min_profit_usd"],
            )

            self.res_decision.setText(result.get("decision", "-"))
            self.res_repay.setText(result.get("repay_usd", "-"))
            self.res_seized.setText(result.get("seized_gross_usd", "-"))
            self.res_fee.setText(result.get("flash_fee_usd", "-"))
            self.res_gas.setText(result.get("gas_usd", "-"))
            self.res_buffer.setText(result.get("safety_buffer_usd", "-"))
            self.res_net.setText(result.get("net_profit_usd", "-"))
            self.res_reason.setText(result.get("reason", "-"))

            if result.get("decision") == "PASS":
                self.res_decision.setStyleSheet("font-size: 16px; font-weight: bold; color: #a6e3a1;")
            else:
                self.res_decision.setStyleSheet("font-size: 16px; font-weight: bold; color: #f38ba8;")

        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "خطا", f"خطا در محاسبه: {str(e)}")
