"""Application settings.

Sensitive data (RPC URL, Graph API Key) is stored in Windows Credential Manager
when available; it is never written to JSON/SQLite and never logged.
"""
import os
import json
import logging
from dataclasses import dataclass, asdict, fields
from pathlib import Path
from typing import Optional

logger = logging.getLogger("rasadbin.settings")

CRED_SERVICE = "RasadBinDesktop"
CRED_RPC_URL = "rpc_url"
CRED_GRAPH_API_KEY = "graph_api_key"


def _credential_manager_available() -> bool:
    """Return True if Windows Credential Manager is available (Windows only)."""
    try:
        import win32cred  # noqa: F401
        return os.name == "nt"
    except Exception:
        return False


def _cred_save(service: str, target: str, value: str) -> bool:
    """Save a credential using Windows Credential Manager. Returns True on success."""
    try:
        import win32cred
        import win32con
        credential = win32cred.CREDENTIAL()
        credential.Type = win32cred.CRED_TYPE_PERSIST
        credential.TargetName = target
        credential.UserName = service
        credential.CredentialBlob = value.encode("utf-16-le")
        credential.Persist = win32cred.CRED_PERSIST_LOCAL_MACHINE
        win32cred.CredWrite(credential, 0)
        return True
    except Exception as e:
        logger.warning(f"Credential save failed for {target}: {e}")
        return False


def _cred_read(service: str, target: str) -> Optional[str]:
    """Read a credential from Windows Credential Manager. Returns None if not found."""
    try:
        import win32cred
        cred = win32cred.CredRead(target, win32cred.CRED_TYPE_PERSIST, 0)
        if not cred:
            return None
        blob = cred["CredentialBlob"]
        if isinstance(blob, bytes):
            blob = blob.decode("utf-16-le")
        return blob
    except Exception:
        return None


def _cred_delete(service: str, target: str) -> bool:
    """Delete a credential. Returns True if deleted or not present."""
    try:
        import win32cred
        win32cred.CredDelete(target, win32cred.CRED_TYPE_PERSIST, 0)
        return True
    except Exception:
        return False


@dataclass
class Settings:
    """Application settings.

    Sensitive fields (rpc_url, graph_api_key) are held in memory but NOT persisted
    to JSON/SQLite. They may be stored in Windows Credential Manager.
    """
    rpc_url: str = ""
    graph_api_key: str = ""
    max_accounts: int = 1000
    max_positions: int = 500
    retry_count: int = 3
    timeout_seconds: int = 30
    health_factor_threshold: float = 1.0
    min_profit_usd: float = 5.0
    dark_mode: bool = True
    language: str = "fa"
    main_project_path: str = ""

    # Non-persisted sensitive values (kept for the current session only)
    _sensitive_persisted: bool = False

    def save(self, app_dir: str):
        """Save NON-sensitive settings to JSON. Sensitive keys are excluded."""
        settings_path = Path(app_dir) / "config" / "user_settings.json"
        settings_path.parent.mkdir(exist_ok=True)
        data = asdict(self)
        # Never persist sensitive keys to JSON
        data.pop("graph_api_key", None)
        data.pop("rpc_url", None)
        with open(settings_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, app_dir: str) -> "Settings":
        """Load non-sensitive settings from JSON; sensitive values are None/empty."""
        settings_path = Path(app_dir) / "config" / "user_settings.json"
        if settings_path.exists():
            try:
                with open(settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Drop sensitive keys that might have been persisted accidentally
                data.pop("graph_api_key", None)
                data.pop("rpc_url", None)
                # Only pass known dataclass fields
                valid = {k: v for k, v in data.items() if k in {f.name for f in fields(cls)}}
                return cls(**valid)
            except Exception as e:
                logger.warning(f"Failed to load settings: {e}")
                return cls()
        return cls()

    def save_sensitive(self, rpc_url: Optional[str] = None,
                       graph_api_key: Optional[str] = None) -> bool:
        """Save sensitive values to Windows Credential Manager.

        Returns True only if the value was actually persisted. On failure returns
        False; caller should show an error (no false success message).
        """
        if rpc_url is not None:
            ok = _cred_save(CRED_SERVICE, CRED_RPC_URL, rpc_url)
            if not ok:
                logger.warning("Failed to persist RPC URL to Credential Manager")
                return False
        if graph_api_key is not None:
            ok = _cred_save(CRED_SERVICE, CRED_GRAPH_API_KEY, graph_api_key)
            if not ok:
                logger.warning("Failed to persist Graph API Key to Credential Manager")
                return False
        # Update in-memory sensitive fields
        if rpc_url is not None:
            self.rpc_url = rpc_url
        if graph_api_key is not None:
            self.graph_api_key = graph_api_key
        self._sensitive_persisted = True
        return True

    def load_sensitive(self) -> bool:
        """Load sensitive values from Windows Credential Manager into memory."""
        rpc = _cred_read(CRED_SERVICE, CRED_RPC_URL)
        if rpc is not None:
            self.rpc_url = rpc
        key = _cred_read(CRED_SERVICE, CRED_GRAPH_API_KEY)
        if key is not None:
            self.graph_api_key = key
        self._sensitive_persisted = bool(rpc is not None or key is not None)
        return self._sensitive_persisted

    def credential_manager_available(self) -> bool:
        return _credential_manager_available()

    def clear_sensitive(self) -> bool:
        """Delete sensitive credentials from Credential Manager."""
        ok = _cred_delete(CRED_SERVICE, CRED_RPC_URL)
        ok = _cred_delete(CRED_SERVICE, CRED_GRAPH_API_KEY) and ok
        self.rpc_url = ""
        self.graph_api_key = ""
        self._sensitive_persisted = False
        return ok


DEFAULT_SETTINGS = Settings()
