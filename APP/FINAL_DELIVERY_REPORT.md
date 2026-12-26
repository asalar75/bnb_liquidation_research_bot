# RasadBin Desktop - v3 Delivery Report
## Delivery: RasadBin_Desktop_v3.zip

## Summary
- **55 tests passed** (33 existing preserved + 22 new v3 tests)
- All Python files compile successfully
- READ-ONLY maintained; no wallet/signer/private key/transaction added
- Project main unchanged

## 1. Files Modified (v2 -> v3)
- `core/scanner_adapter.py` - isolated temp CWD per run, no old-output read, strict JSON validation, missing HF -> unknown, no 1.0 default, child termination on stop
- `core/graph_client.py` - configurable endpoint, API key, typed errors (http/graphql/timeout/config), real GraphQL query, no fabricated data
- `config/settings.py` - real Windows Credential Manager save/load/delete, JSON excludes sensitive keys, load ignores sensitive in JSON, restart persistence, clear_sensitive
- `core/models.py` - `health_factor: Optional[Decimal]`, None distinct from 0, hf_below_threshold False for None, to_dict/from_dict preserve None
- `tests/test_basic.py` - added v3 test classes (ScannerAdapterV3, GraphClientV3, SettingsV3, AccountDataV3, DemoNotAsRealV3)
- `build/build.bat` - path-relative to BAT location, optional icon, dist output, error handling
- `core/account_analyzer.py` - unchanged (already final contract)

## 2. Scanner Contract (verified from main project)
- `scan_liquidation_candidates.py` writes `liquidation_scan_results.json` into its CWD
- No CLI arg for output path (module constant OUTPUT_FILE)
- Uses `GRAPH_API_KEY` env var; RPC_URL is a module constant but env can override
- READ-ONLY; no transaction execution
- Adapter runs scanner in isolated temp CWD so only THIS run's JSON is read

## 3. Test Results (REAL OUTPUT)
```
55 passed in 0.73s
```

## 4. Test Inventory (55 total)
- TestAccountAnalyzer: 19 (preserved + boundary)
- TestScannerAdapter: 3 (preserved)
- TestProfitabilityAdapter: 3 (preserved)
- TestModels: 4 (preserved)
- TestScanStatus: 2 (preserved)
- TestNoTransactionCapability: 2 (preserved)
- TestScannerAdapterV3: 7 (new: missing JSON, invalid JSON, no old output, missing HF -> unknown, valid output completes, DEMO labeled, invalid path -> DEMO)
- TestGraphClientV3: 5 (new: timeout, http error, graphql error, empty data not error, missing key config)
- TestSettingsV3: 5 (new: JSON excludes sensitive, load ignores sensitive, persist false without credmgr, restart persistence)
- TestAccountDataV3: 5 (new: None distinct from 0, to_dict None, from_dict None/0, hf_below_threshold None false)
- TestDemoNotAsRealV3: 1 (new: DEMO not real)

## 5. Implemented (REAL code, mocked in tests)
- ScannerAdapter REAL mode: runs scanner in isolated temp CWD, reads only fresh JSON, missing/invalid -> error, missing HF -> unknown, non-healthy for invalid data, COMPLETE only on valid clean output, stop terminates child
- GraphClient: real GraphQL query via requests, configurable endpoint/key, typed errors, no fabricated data, empty data returned as []
- Settings: real Credential Manager save/load/clear when available; JSON never stores sensitive; load ignores sensitive in JSON; restart persistence for non-sensitive

## 6. Mocked in Tests (NOT live network)
- ScannerAdapter REAL mode: subprocess mocked (no live scan executed)
- GraphClient: requests mocked (no live GraphQL)
- Credential Manager: _cred_save/_cred_read only on Windows; on Linux returns False (test asserts False when not nt)

## 7. Not Tested / Not Implemented (Admitted)
- GUI rendering: PySide6 not available in Linux (NOT TESTED)
- EXE build: PyInstaller not executed in Linux (NOT DONE)
- REAL scanner connection against live RPC/Graph: NOT TESTED (no live scan allowed)
- Windows Credential Manager actual save/load: PLACEHOLDER logic exists; Windows-only runtime, not executed on Linux
- RPCClient live connection: NOT TESTED

## 8. EXE Status
- build.bat updated: relative paths, optional icon (skips if missing), dist output, error checks
- NOT executed (Linux environment). Build must run on Windows.

## 9. Real Scanner Connection Status
- NOT TESTED live. Adapter is designed for it and unit-tested with mocked subprocess. Real connection requires main_project_path and network.

## 10. Security
- READ-ONLY: no wallet/signer/private key/seed/transaction
- No live scan or transaction executed
- Project main unchanged
- No sensitive data in JSON/SQLite/logs
- v3 ZIP contains no sensitive implementations

## 11. Limitations
- Windows Credential Manager is real logic but Windows-only; Linux cannot exercise it (test asserts False)
- GUI/EXE/REAL-scanner/live-network: NOT TESTED on Linux
- Not claiming Production Ready until Windows verification

## 12. Delivery
- RasadBin_Desktop_v3.zip: 40.6 KB, 25 files
- Excludes __pycache__, .pytest_cache, venv, .git, .pyc/.pyo

## 13. Verdict
Delivered scope is complete and all 55 tests pass. GUI/EXE/REAL-scanner/Credential-runtime remain NOT TESTED or PLACEHOLDER per environment. Not Complete/Production-Ready until Windows verification.
