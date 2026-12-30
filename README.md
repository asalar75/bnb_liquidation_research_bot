# BNB Liquidation Research Bot v0.6

Research-only package for Aave BNB Chain liquidation candidate screening.
It **only reads** live chain state via public RPC and The Graph subgraph.
It does **not** sign, submit, or execute transactions; it does not handle
wallets, private keys, or liquidation execution.

## Safety / Read-Only

- No live transaction execution.
- No wallet, private key, or signing logic.
- All contract calls are `view` calls (`getUserAccountData`).
- Outputs are JSON and CSV reports only.

## Requirements

- Python 3.10+
- `web3`, `requests`
- Environment variable `GRAPH_API_KEY` (The Graph gateway key)

Install dependencies:

```bash
python -m pip install web3 requests
```

## Running tests

```bash
python -m unittest discover -s tests -v
```

Run the complete test suite before any live scan. The repository's test count is intentionally not hard-coded here; use unittest discovery to report the current count.

## Running a live scan (Windows PowerShell)

```powershell
$env:GRAPH_API_KEY="your_graph_api_key"
python scan_liquidation_candidates.py
```

Outputs:
- `liquidation_scan_results.json` — full scan results
- `liquidation_scan_results.csv` — tabular per-account results

The script:
1. Fetches open borrower positions from The Graph subgraph.
2. Selects up to `MAX_ACCOUNTS` (default 500).
3. Calls `getUserAccountData` on the Aave Pool for each account.
4. Writes one JSON result per account with its own `snapshot_block`.
5. Never treats an RPC error account as healthy or liquidatable.

## Configuration (`scan_liquidation_candidates.py`)

| Constant | Meaning |
|----------|---------|
| `RPC_URL` | BNB Chain public RPC endpoint |
| `GRAPH_API_KEY` / `SUBGRAPH_ID` | The Graph subgraph for borrower positions |
| `POOL_ADDRESS` | Aave Pool contract on BNB Chain |
| `PAGE_SIZE` | Subgraph page size |
| `MAX_POSITIONS` | Maximum positions to fetch |
| `MAX_ACCOUNTS` | Maximum accounts to validate live |
| `MAX_RPC_RETRIES` | Max retries per account (default 4); total attempts = 1 + MAX_RPC_RETRIES (5) |
| `INITIAL_BACKOFF_SECONDS` | Initial backoff (default 1.0 s) |
| `MAX_BACKOFF_SECONDS` | Cap on backoff (default 30 s) |
| `FIXED_BLOCK_NUMBER` | If set, all reads use this fixed block and no latest-block reads happen |

## Snapshot system

- `initial_block` — the block read from the network at scan start (or `FIXED_BLOCK_NUMBER` if set).
- In normal mode, that same block is passed as `block_identifier` to every account call (no re-reading between accounts); `final_block` is read from the network after the scan completes.
- `snapshot_block` — the block at which each individual account was read; set only on success (None on error).
- `attempted_block` — the block that was requested for that account.
- `block_delta` — `snapshot_block - initial_block`; reported per account.
- The scanner records the The Graph block and RPC block separately.
- Historical RPC header availability is checked with `eth_getBlockByNumber`; each account's contract call is also made at the pinned RPC block.
- RPC errors do not stop other accounts.
- A scan is marked `COMPLETE` only when pagination is complete, no configured cap truncated discovery/validation, all selected account reads succeeded, historical RPC validation succeeded, Graph pagination is pinned, and Graph/RPC block numbers match. Otherwise the result is `PARTIAL`.

## Retry and error handling

- Retry contract per account: 1 initial attempt + `MAX_RPC_RETRIES` retries = `MAX_ATTEMPTS_PER_ACCOUNT` (5) total attempts.
- `retry_count` per account = number of retries performed (0 on first-try success, 4 on full failure).
- `attempts` per account = retries + 1 (1 on first-try success, 5 on full failure).
- `total_retries` in JSON = sum of per-account retries; `total_attempts` = sum of per-account attempts.
- Temporary RPC errors (including `missing trie node`, timeouts, 502/503/504) are retried with exponential backoff plus jitter.
- Permanent errors (e.g. `invalid address`, `execution reverted`) are not retried; their `retry_count` is 0.
- After retries are exhausted, the account status is `RPC ERROR` (with `attempts` = 5 and `retry_count` = 4).
- One account's error never stops the scan of other accounts.
- Accounts with `RPC ERROR` or `VALIDATION ERROR` are never ranked as liquidation candidates.
- On failure, `snapshot_block` stays None; `attempted_block` keeps the requested block.

## RPC limitations (known)

- `missing trie node` / `trie not found` can occur on BNC antiquity nodes when the requested state trie has been pruned or evicted from the gateway cache. Retry usually recovers.
- Rate limits on public RPC endpoints may cause transient 502/503/504; backoff mitigates this.
- All account reads in a scan use one pinned RPC block; cross-source consistency with The Graph is only claimed when the recorded block numbers match and all coverage gates pass.

## Output fields (JSON and CSV)

`account`, `snapshot_block`, `attempted_block`, `block_delta`, `status`, `collateral_usd`, `debt_usd`, `liquidation_threshold`, `health_factor`, `error`, `retry_count`, `attempts`.

JSON summary keys include: `initial_block`, `final_block`, `positions_fetched`, `unique_accounts_found`, `accounts_selected`, `accounts_validated`, `accounts_failed`, `rpc_errors`, `validation_errors`, `total_retries`, `total_attempts`, `max_attempts_per_account`, `coverage_status`, `scan_complete`, `pagination_complete`, `positions_limit_reached`, `accounts_limited`, `graph_block_number`, `rpc_validation_ok`, `historical_state_read_ok`, `consistent_snapshot`, `failed_accounts`, `candidates_count`, `near_count`, `results`.

`status` values:
- `LIQUIDATION CANDIDATE` — health factor < 1
- `NEAR LIQUIDATION` — health factor <= 1.10
- `NOT LIQUIDATABLE NOW` — healthy account
- `NO CURRENT DEBT` — debt is zero
- `VALIDATION ERROR` — health factor unavailable despite non-zero debt, invalid/incomplete account data, or another non-retryable contract/read error
- `RPC ERROR` — RPC failure after retries

## Scan completeness and coverage

The JSON summary includes `coverage_status` (`COMPLETE` or `PARTIAL`), `scan_complete`, `pagination_complete`, `positions_limit_reached`, `accounts_limited`, `graph_block_number`, `rpc_validation_ok`, `historical_state_read_ok`, `consistent_snapshot`, and `failed_accounts`.

A scan is deliberately reported as `PARTIAL` when a page fails, a configured position/account cap is reached, an account read/validation fails, historical RPC validation fails, Graph pagination cannot be block-pinned, or the Graph and RPC block numbers differ. The scanner does not silently upgrade a partial scan to complete.

## Known limitations

- Read-only screening only; no transaction simulation or execution.
- Subgraph data may lag the live chain.
- Public RPC endpoints can be rate-limited.
- `missing trie node` is not fully avoidable on pruned/antiquity nodes.

## Related files

- `bot/profitability.py` — normalized liquidation profitability estimator (offline, research only).
- `tests/test_profitability.py` — unit tests for the profitability estimator.
- `tests/test_scan_liquidation_candidates.py` — unit tests for the live scanner.
- `docs/PRODUCTION_GATES.md` — outstanding production requirements.
