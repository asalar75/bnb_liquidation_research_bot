"""Repository layer for database operations."""
import sqlite3
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from core.models import ScanResult, ScanHistoryEntry, AccountData

logger = logging.getLogger("rasadbin.repository")


class Repository:
    """Repository for scan history and account data."""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def save_scan(self, result: ScanResult) -> bool:
        """Save a scan result to the database."""
        try:
            conn = self._get_conn()
            cur = conn.cursor()
            cur.execute("""
                INSERT OR REPLACE INTO scan_history
                (scan_id, block_number, timestamp, total_accounts, healthy_accounts,
                 risky_accounts, near_liquidation, liquidated_accounts,
                 execution_time, status, opportunities_found)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result.scan_id,
                result.block_number,
                result.timestamp,
                result.total_accounts,
                result.healthy_accounts,
                result.risky_accounts,
                result.near_liquidation,
                result.liquidated_accounts,
                result.execution_time,
                result.status,
                len(result.opportunities),
            ))
            # Save accounts
            for acct in result.opportunities:
                cur.execute("""
                    INSERT INTO accounts
                    (scan_id, address, block_number, timestamp, health_factor,
                     deposited_usd, borrowed_usd, liquidation_threshold,
                     liquidation_bonus, status, is_error, error_message)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    result.scan_id,
                    acct.address,
                    acct.block_number,
                    acct.timestamp,
                    str(acct.health_factor),
                    str(acct.deposited_usd),
                    str(acct.borrowed_usd),
                    str(acct.liquidation_threshold),
                    str(acct.liquidation_bonus),
                    acct.status,
                    1 if acct.is_error else 0,
                    acct.error_message,
                ))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.exception("Failed to save scan")
            return False

    def get_scan_history(self, limit: int = 50) -> List[ScanHistoryEntry]:
        """Get scan history entries."""
        try:
            conn = self._get_conn()
            cur = conn.cursor()
            cur.execute("""
                SELECT scan_id, block_number, timestamp, total_accounts,
                       risky_accounts, opportunities_found, status, execution_time
                FROM scan_history
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            rows = cur.fetchall()
            conn.close()
            return [
                ScanHistoryEntry(
                    scan_id=r["scan_id"],
                    block_number=r["block_number"],
                    timestamp=r["timestamp"],
                    total_accounts=r["total_accounts"],
                    risky_accounts=r["risky_accounts"],
                    opportunities_found=r["opportunities_found"],
                    status=r["status"],
                    duration=r["execution_time"],
                )
                for r in rows
            ]
        except Exception as e:
            logger.exception("Failed to get scan history")
            return []

    def get_scan_details(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed scan results by scan_id."""
        try:
            conn = self._get_conn()
            cur = conn.cursor()
            cur.execute("""
                SELECT * FROM scan_history WHERE scan_id = ?
            """, (scan_id,))
            row = cur.fetchone()
            if not row:
                conn.close()
                return None

            cur.execute("""
                SELECT * FROM accounts WHERE scan_id = ?
            """, (scan_id,))
            acct_rows = cur.fetchall()
            conn.close()

            accounts = []
            for r in acct_rows:
                accounts.append({
                    "address": r["address"],
                    "health_factor": r["health_factor"],
                    "deposited_usd": r["deposited_usd"],
                    "borrowed_usd": r["borrowed_usd"],
                    "status": r["status"],
                    "is_error": bool(r["is_error"]),
                    "error_message": r["error_message"],
                })

            return {
                "scan_id": row["scan_id"],
                "block_number": row["block_number"],
                "timestamp": row["timestamp"],
                "total_accounts": row["total_accounts"],
                "healthy_accounts": row["healthy_accounts"],
                "risky_accounts": row["risky_accounts"],
                "near_liquidation": row["near_liquidation"],
                "liquidated_accounts": row["liquidated_accounts"],
                "execution_time": row["execution_time"],
                "status": row["status"],
                "accounts": accounts,
            }
        except Exception as e:
            logger.exception("Failed to get scan details")
            return None

    def delete_scan(self, scan_id: str) -> bool:
        """Delete a scan record."""
        try:
            conn = self._get_conn()
            cur = conn.cursor()
            cur.execute("DELETE FROM accounts WHERE scan_id = ?", (scan_id,))
            cur.execute("DELETE FROM scan_history WHERE scan_id = ?", (scan_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.exception("Failed to delete scan")
            return False

    def get_opportunities(self, status: str = None,
                          min_hf: float = None,
                          max_hf: float = None) -> List[Dict[str, Any]]:
        """Get accounts matching filters."""
        try:
            conn = self._get_conn()
            cur = conn.cursor()
            query = "SELECT DISTINCT a.* FROM accounts a JOIN scan_history s ON a.scan_id = s.scan_id WHERE a.is_error = 0"
            params = []
            if status:
                query += " AND a.status = ?"
                params.append(status)
            if min_hf is not None:
                query += " AND CAST(a.health_factor AS REAL) <= ?"
                params.append(min_hf)
            if max_hf is not None:
                query += " AND CAST(a.health_factor AS REAL) >= ?"
                params.append(max_hf)
            query += " ORDER BY CAST(a.health_factor AS REAL) ASC"
            cur.execute(query, params)
            rows = cur.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            logger.exception("Failed to get opportunities")
            return []

    def save_setting(self, key: str, value: str):
        """Save a setting."""
        try:
            conn = self._get_conn()
            cur = conn.cursor()
            cur.execute("""
                INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)
            """, (key, value))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.exception("Failed to save setting")

    def load_setting(self, key: str, default: str = None) -> Optional[str]:
        """Load a setting."""
        try:
            conn = self._get_conn()
            cur = conn.cursor()
            cur.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
            row = cur.fetchone()
            conn.close()
            return row["value"] if row else default
        except Exception:
            return default
