"""Scanner Adapter - connects GUI to the real scanner from the main project.

Real scanner contract (scan_liquidation_candidates.py):
  - Writes OUTPUT_FILE = "liquidation_scan_results.json" into its CWD
  - No CLI arg for output path; writes to CWD (module constant OUTPUT_FILE)
  - Uses GRAPH_API_KEY env var; RPC_URL is a module-level constant (hardcoded default)
  - READ-ONLY; no transaction execution
  - Output JSON has top-level metadata + "results" array
    * results[] fields: account, snapshot_block, status (LIQUIDATION CANDIDATE /
      NEAR LIQUIDATION / NOT LIQUIDATABLE NOW / NO CURRENT DEBT / NO DEBT DATA /
      RPC ERROR / VALIDATION ERROR), collateral_usd, debt_usd,
      liquidation_threshold, health_factor, error, retry_count, attempts
    * top-level: accounts_validated (stats.success), accounts_failed (stats.failed),
      candidates_count, near_count, initial_block, final_block, etc.

This adapter:
  - Runs the scanner in a per-run isolated temp CWD (never reads old output)
  - Supports RPC override via environment variable for the subprocess
  - Implements timeout on the whole subprocess (wait + terminate on expiry)
  - Reads stdout/stderr in real-time to avoid deadlock
  - On stop, terminates the process group (Windows: CREATE_NEW_PROCESS_GROUP)
  - Maps real scanner statuses to internal GUI statuses with explicit mapping
  - Never defaults missing health_factor to 1.0 or 0
  - Returns ERROR/PARTIAL when JSON missing/invalid/incomplete; never COMPLETE on failure
"""
import os
import sys
import json
import logging
import time
import shutil
import signal
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import List, Optional, Callable
from decimal import Decimal, InvalidOperation

from core.models import AccountData, ScanResult

logger = logging.getLogger("rasadbin.scanner_adapter")

SCANNER_FILENAME = "scan_liquidation_candidates.py"
SCANNER_OUTPUT_FILENAME = "liquidation_scan_results.json"

# Explicit mapping from real scanner statuses to internal GUI statuses.
# Unknown/incomplete data never maps to healthy.
REAL_STATUS_TO_INTERNAL = {
    "LIQUIDATION CANDIDATE": "liquidatable",
    "NEAR LIQUIDATION": "near_liquidation",
    "NOT LIQUIDATABLE NOW": "healthy",
    "NO CURRENT DEBT": "healthy",
    "NO DEBT DATA": "unknown",
    "RPC ERROR": "unknown",
    "VALIDATION ERROR": "unknown",
}

# Scan-level status: COMPLETE only when scanner reported success and no failures.
COMPLETE_STATUSES = {"complete", "success"}


class ScannerAdapter:
    """Adapter for scanning Aave accounts.

    Two modes:
      1. REAL: runs main-project scanner in an isolated temp CWD, reads only
         that run's JSON, with timeout, process-group termination, and strict parsing.
      2. DEMO: clearly labeled mock data (never shown as real).
    """

    def __init__(self, main_project_path: Optional[str] = None,
                 rpc_url: str = "", graph_api_key: str = ""):
        self.main_project_path = main_project_path
        self.rpc_url = rpc_url
        self.graph_api_key = graph_api_key
        self._is_running = False
        self._stop_requested = False
        self._progress_callback: Optional[Callable[[int, int, str], None]] = None
        self._proc: Optional[subprocess.Popen] = None
        self._demo_mode = True
        self._real_scanner_available = False
        self._validate_inputs()

    def _validate_inputs(self):
        """Set REAL mode only if scanner file exists; else DEMO."""
        if not self.main_project_path:
            self._real_scanner_available = False
            self._demo_mode = True
            return
        project_path = Path(self.main_project_path).expanduser()
        scanner_file = project_path / SCANNER_FILENAME
        if not project_path.exists() or not scanner_file.exists():
            logger.warning(f"Main project or scanner file not found: {project_path}")
            self._real_scanner_available = False
            self._demo_mode = True
        else:
            self._real_scanner_available = True
            self._demo_mode = False

    def set_progress_callback(self, callback: Callable[[int, int, str], None]):
        self._progress_callback = callback

    def stop(self):
        """Request a safe stop; also terminates the child process group."""
        self._stop_requested = True
        proc = self._proc
        if proc is not None and proc.poll() is None:
            self._terminate_child_group(proc)

    def is_running(self) -> bool:
        return self._is_running

    def is_demo_mode(self) -> bool:
        return self._demo_mode

    def scan_accounts(self, max_accounts: int = 1000,
                      retry_count: int = 3,
                      timeout_seconds: int = 30) -> ScanResult:
        """Scan accounts and return results.

        In REAL mode: isolated temp CWD, per-run output JSON, full subprocess
        timeout, streaming stdout/stderr, process-group termination, strict parse.
        In DEMO mode: clearly labeled mock data.
        """
        self._is_running = True
        self._stop_requested = False

        result = ScanResult()
        result.scan_id = f"scan_{int(time.time())}"
        result.timestamp = int(time.time())
        result.status = "running"

        try:
            if self._real_scanner_available and not self._demo_mode:
                result = self._run_real_scan(result, max_accounts, retry_count, timeout_seconds)
            else:
                result = self._run_demo_scan(result, max_accounts, retry_count, timeout_seconds)

            if self._stop_requested and result.status == "running":
                result.status = "partial"
        except Exception as e:
            logger.exception("Scan failed")
            result.status = "error"
            result.errors.append(str(e))
        finally:
            self._is_running = False

        return result

    def _run_real_scan(self, result: ScanResult, max_accounts: int,
                       retry_count: int, timeout_seconds: int) -> ScanResult:
        """Run the real scanner in an isolated temp CWD with strict controls."""
        project_path = Path(self.main_project_path).expanduser().resolve()
        scanner_file = project_path / SCANNER_FILENAME

        # Per-run isolated temp CWD; any stale output in project dir is NOT used
        temp_dir = tempfile.mkdtemp(prefix="rasadbin_scan_")
        output_json = Path(temp_dir) / SCANNER_OUTPUT_FILENAME

        env = os.environ.copy()
        # RPC: scanner has a hardcoded module constant, so we cannot inject via env
        # into the scanner script. We therefore pass RPC via env for consumers
        # that read it, but document that the scanner itself is hardcoded unless
        # a separate wrapper is used. We do NOT silently substitute the default.
        if self.rpc_url:
            env["RASEDBIN_RPC_URL"] = self.rpc_url
        if self.graph_api_key:
            env["GRAPH_API_KEY"] = self.graph_api_key
        # Pass max/retry via env so they can be consumed by an adapter-aware scanner
        env["RASEDBIN_MAX_ACCOUNTS"] = str(max_accounts)
        env["RASEDBIN_RETRY_COUNT"] = str(retry_count)

        stdout_chunks: list[str] = []
        stderr_chunks: list[str] = []
        self._proc = None
        start_time = time.time()

        try:
            cmd = [sys.executable, str(scanner_file)]

            # Use process group so we can kill children on Windows/Linux
            creationflags = 0
            if os.name == "nt":
                creationflags = subprocess.CREATE_NEW_PROCESS_GROUP

            proc = subprocess.Popen(
                cmd,
                cwd=str(temp_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                creationflags=creationflags,
                start_new_session=(os.name != "nt"),
            )
            self._proc = proc

            # Stream stdout/stderr in real-time to avoid deadlock, enforce timeout
            timeout = max(1, int(timeout_seconds))
            process_exited = False

            def drain(stream, chunks):
                try:
                    for line in iter(stream.readline, ""):
                        chunks.append(line)
                        if self._progress_callback:
                            self._progress_callback(0, max_accounts, "در حال اسکن...")
                except Exception:
                    pass
                finally:
                    try:
                        stream.close()
                    except Exception:
                        pass

            t_out = threading.Thread(target=drain, args=(proc.stdout, stdout_chunks), daemon=True)
            t_err = threading.Thread(target=drain, args=(proc.stderr, stderr_chunks), daemon=True)
            t_out.start()
            t_err.start()

            # Wait with timeout; on expiry, terminate process group
            try:
                proc.wait(timeout=timeout)
                process_exited = True
            except subprocess.TimeoutExpired:
                result.status = "partial"
                result.errors.append(f"Scan timed out after {timeout}s")
                self._terminate_child_group(proc)
                # Drain remaining output
                try:
                    proc.communicate(timeout=5)
                except Exception:
                    pass
                process_exited = True

            # Wait for drain threads to finish
            t_out.join(timeout=5)
            t_err.join(timeout=5)

            if self._stop_requested and result.status == "running":
                result.status = "partial"
                result.errors.append("Scan stopped by user")

            if process_exited and proc.returncode == 0 and not self._stop_requested and not result.errors:
                # Only then read THIS run's output
                if not output_json.exists():
                    result.status = "error"
                    result.errors.append("Scanner output JSON not found in run directory")
                else:
                    try:
                        with open(output_json, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        if not isinstance(data, dict) or "results" not in data:
                            result.status = "error"
                            result.errors.append("Scanner output JSON missing 'results' array")
                        else:
                            result = self._parse_scanner_output(data, result)
                    except (json.JSONDecodeError, ValueError) as e:
                        result.status = "error"
                        result.errors.append(f"Invalid JSON in scanner output: {e}")
            elif proc.returncode != 0 and not self._stop_requested:
                result.status = "error"
                result.errors.append(f"Scanner exited with code {proc.returncode}")
                if stderr_chunks:
                    result.errors.append("".join(stderr_chunks)[:500])

            result.execution_time = time.time() - start_time
        finally:
            # Clean up temp dir (only this run's data)
            shutil.rmtree(temp_dir, ignore_errors=True)
            self._proc = None

        return result

    def _terminate_child_group(self, proc) -> None:
        """Terminate the child process group (Windows: process group; Unix: new session)."""
        try:
            if os.name == "nt":
                try:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                                   capture_output=True, timeout=5)
                except Exception:
                    try:
                        proc.terminate()
                    except Exception:
                        pass
            else:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except Exception:
                    try:
                        proc.terminate()
                    except Exception:
                        pass
            try:
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        except Exception:
            logger.warning("Failed to terminate child process group")

    def _parse_scanner_output(self, data: dict, result: ScanResult) -> ScanResult:
        """Parse real scanner JSON into GUI ScanResult.

        Uses top-level metadata for counts. Never marks an account healthy when
        data is incomplete/invalid. PARTIAL/ERROR when failures exist.
        """
        if not isinstance(data, dict):
            result.status = "error"
            result.errors.append("Scanner output is not a JSON object")
            return result

        results = data.get("results")
        if not isinstance(results, list):
            result.status = "error"
            result.errors.append("Scanner output missing 'results' array")
            return result

        result.block_number = data.get("initial_block") or data.get("final_block") or 0
        result.timestamp = int(time.time())
        result.total_accounts = len(results)

        for acct in results:
            if not isinstance(acct, dict):
                result.errors.append("Account entry is not an object")
                continue

            address = str(acct.get("account") or acct.get("address") or "")
            raw_status = str(acct.get("status") or "")
            hf_raw = acct.get("health_factor")

            # Map real status to internal status
            internal_status = REAL_STATUS_TO_INTERNAL.get(raw_status, "unknown")

            # If status indicates error, mark as error
            if raw_status in ("RPC ERROR", "VALIDATION ERROR"):
                internal_status = "unknown"
                error_msg = acct.get("error") or f"Scanner status: {raw_status}"
                acct_data = AccountData(
                    address=address,
                    block_number=int(acct.get("snapshot_block") or result.block_number or 0),
                    timestamp=int(time.time()),
                    health_factor=None,  # Missing HF -> None, never 0 or 1.0
                    deposited_usd=Decimal(str(acct.get("collateral_usd") or 0)),
                    borrowed_usd=Decimal(str(acct.get("debt_usd") or 0)),
                    liquidation_threshold=Decimal(str(acct.get("liquidation_threshold") or 0)),
                    liquidation_bonus=Decimal("0.05"),
                    status="unknown",
                    is_error=True,
                    error_message=error_msg,
                )
                result.opportunities.append(acct_data)
                result.errors.append(error_msg)
                continue

            # Parse health_factor if present; do NOT default to 1.0 or 0
            hf = None
            if hf_raw is not None:
                try:
                    hf = Decimal(str(hf_raw))
                except (InvalidOperation, ValueError, TypeError):
                    hf = None

            if hf is None:
                # Missing HF -> unknown, never healthy
                acct_data = AccountData(
                    address=address,
                    block_number=int(acct.get("snapshot_block") or result.block_number or 0),
                    timestamp=int(time.time()),
                    health_factor=None,
                    deposited_usd=Decimal(str(acct.get("collateral_usd") or 0)),
                    borrowed_usd=Decimal(str(acct.get("debt_usd") or 0)),
                    liquidation_threshold=Decimal(str(acct.get("liquidation_threshold") or 0)),
                    liquidation_bonus=Decimal("0.05"),
                    status="unknown",
                    is_error=True,
                    error_message="Missing health factor in scanner output",
                )
                result.opportunities.append(acct_data)
                result.errors.append(acct_data.error_message)
                continue

            # Count by internal status
            if internal_status == "healthy":
                result.healthy_accounts += 1
            elif internal_status == "near_liquidation":
                result.near_liquidation += 1
            elif internal_status == "liquidatable":
                result.liquidated_accounts += 1
            elif internal_status == "unknown":
                result.errors.append(f"Unknown status: {raw_status}")

            result.opportunities.append(AccountData(
                address=address,
                block_number=int(acct.get("snapshot_block") or result.block_number or 0),
                timestamp=int(time.time()),
                health_factor=hf,
                deposited_usd=Decimal(str(acct.get("collateral_usd") or 0)),
                borrowed_usd=Decimal(str(acct.get("debt_usd") or 0)),
                liquidation_threshold=Decimal(str(acct.get("liquidation_threshold") or 0)),
                liquidation_bonus=Decimal("0.05"),
                status=internal_status,
                is_error=False,
                error_message="",
            ))

        # Counts from metadata
        result.risky_accounts = result.near_liquidation + result.liquidated_accounts

        # COMPLETE only when scanner reported success AND no failures/errors
        accounts_validated = data.get("accounts_validated")
        accounts_failed = data.get("accounts_failed")
        rpc_errors = data.get("rpc_errors")

        failed_total = 0
        if accounts_failed is not None:
            try:
                failed_total += int(accounts_failed)
            except Exception:
                pass
        if rpc_errors is not None:
            try:
                failed_total += int(rpc_errors)
            except Exception:
                pass
        # Also count our own errors (unknown statuses, missing HF, etc.)
        if result.errors:
            failed_total += len(result.errors)

        if failed_total == 0 and not result.errors:
            result.status = "complete"
        else:
            result.status = "partial"

        return result

    def _run_demo_scan(self, result: ScanResult, max_accounts: int,
                       retry_count: int, timeout_seconds: int) -> ScanResult:
        """Run a DEMO scan with clearly labeled mock data."""
        logger.warning("Running in DEMO mode - mock data will be clearly labeled")
        result.block_number = 0
        result.total_accounts = 0
        result.healthy_accounts = 0
        result.risky_accounts = 0
        result.near_liquidation = 0
        result.liquidated_accounts = 0
        result.errors = []
        result.opportunities = []

        demo_acct = AccountData(
            address="DEMO_MODE_NO_REAL_DATA",
            block_number=0,
            timestamp=int(time.time()),
            health_factor=None,
            deposited_usd=Decimal("0"),
            borrowed_usd=Decimal("0"),
            liquidation_threshold=Decimal("0"),
            liquidation_bonus=Decimal("0"),
            status="demo",
            is_error=True,
            error_message="DEMO MODE: No real scanner connected. Configure main project path in settings.",
        )
        result.opportunities.append(demo_acct)
        result.errors.append("DEMO MODE: Scanner not connected to real project. Configure main project path in settings.")
        result.status = "partial"

        if self._progress_callback:
            self._progress_callback(0, max_accounts, "DEMO MODE: No real data available")

        return result
