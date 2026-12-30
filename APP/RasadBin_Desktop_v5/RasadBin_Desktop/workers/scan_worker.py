"""Scan worker - runs scanning in a background thread to keep GUI responsive."""
import logging
import time

from PySide6.QtCore import QThread, Signal
from core.scanner_adapter import ScannerAdapter
from core.models import ScanResult

logger = logging.getLogger("rasadbin.scan_worker")


class ScanWorker(QThread):
    """Background worker for scanning accounts."""

    # Signals
    progress = Signal(int, int, str)       # current, total, message
    log = Signal(str)                      # log message
    finished = Signal(object)              # ScanResult
    error = Signal(str)                    # error message

    def __init__(self, adapter: ScannerAdapter, max_accounts: int = 1000,
                 retry_count: int = 3, timeout: int = 30):
        super().__init__()
        self.adapter = adapter
        self.max_accounts = max_accounts
        self.retry_count = retry_count
        self.timeout = timeout
        self._is_running = True

    def run(self):
        """Execute the scan in background."""
        try:
            self.adapter.set_progress_callback(self._on_progress)
            self.log.emit("شروع اسکن...")
            result = self.adapter.scan_accounts(
                max_accounts=self.max_accounts,
                retry_count=self.retry_count,
                timeout_seconds=self.timeout,
            )
            self.log.emit(f"اسکنpleted. وضعیت: {result.status}")
            self.finished.emit(result)
        except Exception as e:
            logger.exception("Scan worker failed")
            self.error.emit(str(e))
        finally:
            self._is_running = False

    def _on_progress(self, current: int, total: int, message: str):
        if not self._is_running:
            return
        self.progress.emit(current, total, message)

    def stop(self):
        """Request safe stop."""
        self._is_running = False
        self.adapter.stop()
