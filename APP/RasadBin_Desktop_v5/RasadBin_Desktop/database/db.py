"""Database initialization for RasadBin Desktop."""
import sqlite3
import os
import logging

logger = logging.getLogger("rasadbin.database")


def init_db(db_path: str) -> sqlite3.Connection:
    """Initialize the SQLite database and return a connection."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    _create_tables(conn)
    logger.info(f"Database initialized at {db_path}")
    return conn


def _create_tables(conn: sqlite3.Connection):
    """Create all required tables."""
    cur = conn.cursor()

    # Scan history table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS scan_history (
            scan_id TEXT PRIMARY KEY,
            block_number INTEGER,
            timestamp INTEGER,
            total_accounts INTEGER DEFAULT 0,
            healthy_accounts INTEGER DEFAULT 0,
            risky_accounts INTEGER DEFAULT 0,
            near_liquidation INTEGER DEFAULT 0,
            liquidated_accounts INTEGER DEFAULT 0,
            execution_time REAL DEFAULT 0,
            status TEXT DEFAULT 'pending',
            opportunities_found INTEGER DEFAULT 0
        )
    """)

    # Accounts table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id TEXT,
            address TEXT,
            block_number INTEGER,
            timestamp INTEGER,
            health_factor TEXT,
            deposited_usd TEXT,
            borrowed_usd TEXT,
            liquidation_threshold TEXT,
            liquidation_bonus TEXT,
            status TEXT,
            is_error INTEGER DEFAULT 0,
            error_message TEXT,
            FOREIGN KEY (scan_id) REFERENCES scan_history(scan_id)
        )
    """)

    # Settings table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    conn.commit()
