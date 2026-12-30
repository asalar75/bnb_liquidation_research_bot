import os
import json
import csv
import time
import random
import requests
from decimal import Decimal
from datetime import datetime, timezone
from web3 import Web3

# ---------------- CONFIG ----------------

RPC_URL = "https://bsc-dataseed.bnbchain.org"

GRAPH_API_KEY = os.getenv("GRAPH_API_KEY")
SUBGRAPH_ID = "43jbGkvSw55sMvYyF6MZieksmJbajMu3hNGF8PN9ucuP"

POOL_ADDRESS = Web3.to_checksum_address(
    "0x6807dc923806fE8Fd134338EABCA509979a7e0cB"
)

MARKET_IDS = [
    "0x00901a076785e0906d1028c7d6372d247bec7d61",
    "0x2e94171493fabe316b6205f1585779c887771e2f",
    "0x4199cc1f5ed0d796563d7ccb2e036253e2c18281",
    "0x56a7ddc4e848ebf43845854205ad71d5d5f72d3d",
    "0x75bd1a659bdc62e4c313950d44a2416fab43e785",
    "0x9b00a09492a626678e5a3009982191586c444df9",
    "0xa9251ca9de909cb71783723713b21e4233fbf1b1",
    "0xbdfd4e51d3c14a232135f04988a42576efb31519",
]

PAGE_SIZE = 1000
MAX_POSITIONS = 5000
MAX_ACCOUNTS = 500

OUTPUT_FILE = "liquidation_scan_results.json"
OUTPUT_CSV = "liquidation_scan_results.csv"

# Retry policy for temporary RPC failures (incl. missing trie node)
# Contract:
#   1 initial attempt + MAX_RPC_RETRIES retries = 1 + MAX_RPC_RETRIES total attempts
#   retry_count per account = number of retries performed (0 on first-try success)
#   On full failure retry_count == MAX_RPC_RETRIES (4) and attempts == 5
MAX_RPC_RETRIES = 4
MAX_ATTEMPTS_PER_ACCOUNT = 1 + MAX_RPC_RETRIES  # 5
INITIAL_BACKOFF_SECONDS = 1.0
MAX_BACKOFF_SECONDS = 30.0

# If set, all reads are performed against this fixed block number
# instead of the latest block. READ-ONLY only.
FIXED_BLOCK_NUMBER = None

POOL_ABI = [{
    "inputs": [{"name": "user", "type": "address"}],
    "name": "getUserAccountData",
    "outputs": [
        {"name": "totalCollateralBase", "type": "uint256"},
        {"name": "totalDebtBase", "type": "uint256"},
        {"name": "availableBorrowsBase", "type": "uint256"},
        {"name": "currentLiquidationThreshold", "type": "uint256"},
        {"name": "ltv", "type": "uint256"},
        {"name": "healthFactor", "type": "uint256"}
    ],
    "stateMutability": "view",
    "type": "function"
}]


def get_subgraph_url():
    if not GRAPH_API_KEY:
        raise RuntimeError(
            "GRAPH_API_KEY is missing. Set it in CMD first."
        )
    return (
        "https://gateway.thegraph.com/api/"
        + GRAPH_API_KEY
        + "/subgraphs/id/"
        + SUBGRAPH_ID
    )


def _subgraph_query_page(url, offset, graph_block_number=None, page_size=None):
    """Fetch one deterministic page; include _meta only on the first page."""
    page_size = PAGE_SIZE if page_size is None else page_size
    block_clause = (
        ", block: { number: %d }" % graph_block_number
        if graph_block_number is not None else ""
    )
    meta_field = """
      _meta {
        block {
          number
          timestamp
        }
      }
    """ if offset == 0 else ""
    query = """
    {
      positions(
        first: %d,
        skip: %d,
        orderBy: id,
        orderDirection: asc,
        where: {
          market_in: %s,
          side: BORROWER,
          balance_gt: "0",
          hashClosed: null
        }%s
      ) {
        id
        account { id }
      }
      %s
    }
    """ % (page_size, offset, json.dumps(MARKET_IDS), block_clause, meta_field)
    response = requests.post(url, json={"query": query}, timeout=60)
    if response.status_code != 200:
        raise RuntimeError("Graph HTTP error: " + str(response.status_code))
    result = response.json()
    if "errors" in result:
        raise RuntimeError("GraphQL error: " + str(result["errors"]))
    if not isinstance(result.get("data"), dict):
        raise RuntimeError("Graph response is missing data")
    return result


def _extract_accounts(positions, accounts):
    for position in positions:
        account = position.get("account") or {}
        address = account.get("id")
        if not address:
            continue
        try:
            address = Web3.to_checksum_address(address)
        except Exception:
            continue
        if int(address, 16) == 0:
            continue
        if address.lower() == "0x000000000000000000000000000000000000dead":
            continue
        accounts.add(address)


def fetch_accounts():
    """
    Fetch every available borrower-position page.

    Returns:
      (total_positions, accounts, graph_block_number, graph_timestamp,
       graph_error, pagination_complete, block_pinning_supported,
       positions_limit_reached)
    """
    url = get_subgraph_url()
    accounts = set()
    total_positions = 0
    graph_block_number = None
    graph_timestamp = None
    graph_error = None
    pagination_complete = False
    block_pinning_supported = None
    positions_limit_reached = False

    print("\nFetching open borrower positions...")
    try:
        first_page_size = min(PAGE_SIZE, MAX_POSITIONS)
        first = _subgraph_query_page(url, 0, page_size=first_page_size)
        meta = first["data"].get("_meta") or {}
        block_meta = meta.get("block") or {}
        if block_meta.get("number") is not None:
            graph_block_number = int(block_meta["number"])
        if block_meta.get("timestamp") is not None:
            graph_timestamp = int(block_meta["timestamp"])
        positions = first["data"].get("positions") or []
        total_positions += len(positions)
        _extract_accounts(positions, accounts)
        if len(positions) < first_page_size:
            pagination_complete = True
            block_pinning_supported = True
    except Exception as exc:
        graph_error = str(exc)
        return (total_positions, sorted(accounts), graph_block_number,
                graph_timestamp, graph_error, False,
                block_pinning_supported, positions_limit_reached)

    offset = len(positions)
    while not pagination_complete:
        if total_positions >= MAX_POSITIONS:
            positions_limit_reached = True
            break
        requested_page_size = min(PAGE_SIZE, MAX_POSITIONS - total_positions)
        try:
            if block_pinning_supported is not False and graph_block_number is not None:
                try:
                    result = _subgraph_query_page(
                        url, offset, graph_block_number, requested_page_size
                    )
                    block_pinning_supported = True
                except RuntimeError as exc:
                    message = str(exc).lower()
                    if "block" not in message and "unknown" not in message:
                        raise
                    block_pinning_supported = False
                    result = _subgraph_query_page(
                        url, offset, page_size=requested_page_size
                    )
            else:
                result = _subgraph_query_page(
                    url, offset, page_size=requested_page_size
                )
                if block_pinning_supported is None:
                    block_pinning_supported = False
            positions = result["data"].get("positions") or []
        except Exception as exc:
            graph_error = str(exc)
            break

        if not positions:
            pagination_complete = True
            break
        total_positions += len(positions)
        _extract_accounts(positions, accounts)
        print("Positions fetched:", total_positions, "| Unique accounts:", len(accounts))
        offset += len(positions)
        if len(positions) < requested_page_size:
            pagination_complete = True
            break
        if total_positions >= MAX_POSITIONS:
            positions_limit_reached = True
            break
        time.sleep(0.2)

    return (total_positions, sorted(accounts), graph_block_number,
            graph_timestamp, graph_error, pagination_complete,
            block_pinning_supported, positions_limit_reached)


# ---------------- RETRY / CLASSIFICATION ----------------

RETRYABLE_RPC_TOKENS = (
    "missing trie node",
    "trie node missing",
    "trie not found",
    "state not available",
    "timeout",
    "deadline exceeded",
    "read timeout",
    "connect timeout",
    "connection",
    "network",
    "gateway",
    "502",
    "503",
    "504",
    "internal error",
    "server error",
    "invalid response",
)


def is_retryable_rpc_error(exc: Exception) -> bool:
    """
    خطاهای موقت RPC را تشخیص می‌دهد که retry justified است.

    \"missing trie node\" در نودهای BSC در antiquity زمانی رخ می‌دهد که
    درخواست state view برای بلوکی whose trie ساختارها از طریق کش گیت
    منقضی شده یا pruned شده است. retry با بازه افزایشی معمولاً موفق است.
    """
    msg = str(exc).lower()
    return any(token in msg for token in RETRYABLE_RPC_TOKENS)


def call_get_user_account_data(pool, account, w3, block_identifier=None):
    """
    getUserAccountData را با exponential backoff صدا می‌زند.

    قرارداد شمارش:
      - تلاش اولیه: ۱
      - حداکثر retryها: MAX_RPC_RETRIES (۴)
      - حداکثر کل تلاش‌ها: ۱ + MAX_RPC_RETRIES (۵)
      - retry_count = تعداد retryهای انجام‌شده (نه کل تلاش‌ها)
      - در موفقیت: retry_count = attempts - ۱
      - در شکست کامل: retry_count = MAX_RPC_RETRIES (۴)، attempts = ۵
        و Exception آن‌ها را به‌عنوان .retry_count و .attempts می‌چسباند.

    اگر block_identifier داده شود، w3.eth.block_number هرگز فراخوانی نمی‌شود
    و تمام خواندن‌ها در همان بلوک ثابت انجام می‌گیرند (بدون fallback).
    """
    last_exc = None
    attempts = 0
    retries = 0

    for attempt in range(1, MAX_ATTEMPTS_PER_ACCOUNT + 1):
        attempts += 1
        try:
            call_kwargs = {}
            if block_identifier is not None:
                call_kwargs["block_identifier"] = block_identifier

            data = pool.functions.getUserAccountData(
                account
            ).call(**call_kwargs)

            block_number = block_identifier if block_identifier is not None \
                else w3.eth.block_number

            return data, block_number, retries
        except Exception as exc:
            last_exc = exc
            if not is_retryable_rpc_error(exc):
                exc.retry_count = retries
                exc.attempts = attempts
                raise
            if attempts < MAX_ATTEMPTS_PER_ACCOUNT:
                retries += 1
                sleep = min(
                    INITIAL_BACKOFF_SECONDS * (2 ** (attempt - 1))
                    + random.uniform(0, 0.5),
                    MAX_BACKOFF_SECONDS,
                )
                time.sleep(sleep)
            else:
                break

    last_exc.retry_count = retries
    last_exc.attempts = attempts
    raise last_exc


def classify_account(debt: Decimal, hf) -> str:
    """
    وضعیت حساب را بر اساس debt و health factor clasificación می‌کند.

    hf=None یعنی داده‌ی HF در دسترس نیست.
    هرگز صرفاً به دلیل خطای RPC 'سالم' یا 'قابل لیکوییدیشن' علامت نمی‌گیرد.
    """
    if debt == 0:
        return "NO CURRENT DEBT"
    if hf is None:
        return "VALIDATION ERROR"
    if hf < 1:
        return "LIQUIDATION CANDIDATE"
    if hf <= Decimal("1.10"):
        return "NEAR LIQUIDATION"
    return "NOT LIQUIDATABLE NOW"


def is_valid_account_status(status: str) -> bool:
    """فقط وضعیت‌های معتبر جهت رتبه‌بندی فرصت‌ها."""
    return status in (
        "NO CURRENT DEBT",
        "LIQUIDATION CANDIDATE",
        "NEAR LIQUIDATION",
        "NOT LIQUIDATABLE NOW",
    )


def validate_account(pool, account, w3, block_identifier, initial_block):
    """
    یک حساب را اعتبارسنجی می‌کند و آیتم نتیجه را برمی‌گرداند.

    - snapshot_block: فقط هنگام موفقیت برابر بلوکی تنظیم می‌شود که
      درخواست در آن اجرا شده است؛ در خطا None است و attempted_block
      نشان‌دهنده بلوک درخواستی است.
    - retry_count: تعداد retryهای انجام‌شده (۴ در شکست کامل).
    - attempts: کل تلاش‌ها (۵ در شکست کامل).
    - RPC ERROR هرگز به‌عنوان سالم یا Liquidation Candidate رتبه‌بندی نمی‌شود.
    """
    item = {
        "account": account,
        "snapshot_block": None,
        "attempted_block": block_identifier,
        "block_delta": None,
        "status": None,
        "collateral_usd": None,
        "debt_usd": None,
        "liquidation_threshold": None,
        "health_factor": None,
        "error": None,
        "retry_count": 0,
        "attempts": 0,
    }

    try:
        data, block_number, retry_count = call_get_user_account_data(
            pool, account, w3, block_identifier
        )
        item["snapshot_block"] = block_number
        item["retry_count"] = retry_count
        item["attempts"] = retry_count + 1  # retries + initial

        if initial_block is not None:
            item["block_delta"] = block_number - initial_block

        collateral = Decimal(data[0]) / Decimal(10**8)
        debt = Decimal(data[1]) / Decimal(10**8)
        liquidation_threshold = int(data[3])
        hf_raw = int(data[5])

        if hf_raw >= 2**256 - 1:
            hf = None
        else:
            hf = Decimal(hf_raw) / Decimal(10**18)

        item["collateral_usd"] = float(collateral)
        item["debt_usd"] = float(debt)
        item["liquidation_threshold"] = liquidation_threshold
        item["health_factor"] = float(hf) if hf is not None else None
        item["status"] = classify_account(debt, hf)
        if debt > 0 and hf is None:
            item["error"] = "Health factor is unavailable for an account with non-zero debt"

    except Exception as exc:
        item["error"] = str(exc)
        item["retry_count"] = getattr(exc, "retry_count", 0)
        item["attempts"] = getattr(exc, "attempts", item["retry_count"] + 1)

        if is_retryable_rpc_error(exc):
            item["status"] = "RPC ERROR"
        else:
            item["status"] = "VALIDATION ERROR"

    return item


def build_output(results, stats, positions_fetched, unique_accounts_found,
                 accounts_selected, initial_block, final_block, chain_id=56):
    """
    خروجی JSON را از نتایج و آمار می‌سازد.
    """
    candidates = [
        x for x in results
        if x["status"] == "LIQUIDATION CANDIDATE"
        and is_valid_account_status(x["status"])
    ]

    near = [
        x for x in results
        if x["status"] == "NEAR LIQUIDATION"
        and is_valid_account_status(x["status"])
    ]

    return {
        "scan_time_utc": datetime.now(timezone.utc).isoformat(),
        "chain_id": chain_id,
        "initial_block": initial_block,
        "final_block": final_block,
        "positions_fetched": positions_fetched,
        "unique_accounts_found": unique_accounts_found,
        "accounts_selected": accounts_selected,
        "accounts_validated": stats["success"],
        "accounts_failed": stats["failed"],
        "rpc_errors": stats["rpc_errors"],
        "total_retries": stats["total_retries"],
        "total_attempts": stats["total_attempts"],
        "max_attempts_per_account": MAX_ATTEMPTS_PER_ACCOUNT,
        "results": results,
        "candidates_count": len(candidates),
        "near_count": len(near),
    }


def write_outputs(output, results):
    """نتایج را به JSON و CSV (در فایل‌های پیکربندی‌شده) می‌نویسد."""
    csv_fields = [
        "account",
        "snapshot_block",
        "attempted_block",
        "block_delta",
        "status",
        "collateral_usd",
        "debt_usd",
        "liquidation_threshold",
        "health_factor",
        "error",
        "retry_count",
        "attempts",
    ]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=2)

    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=csv_fields)
        writer.writeheader()
        for item in results:
            writer.writerow({k: item.get(k) for k in csv_fields})


def validate_historical_rpc(w3, block_number):
    """Validate that the RPC can resolve the requested historical block header."""
    try:
        header = w3.eth.get_block(block_number)
        number = header["number"] if isinstance(header, dict) else header.number
        if int(number) != int(block_number):
            return False, "RPC returned a different block number"
        return True, None
    except Exception as exc:
        return False, str(exc)


def evaluate_scan_completeness(pagination_complete, positions_limit_reached,
                                 accounts_limited, failed_accounts,
                                 rpc_validation_ok, historical_state_read_ok,
                                 graph_error, block_pinning_supported,
                                 graph_block_number, rpc_block_number):
    """Return conservative scan coverage and snapshot-consistency flags."""
    consistent = bool(
        pagination_complete
        and not positions_limit_reached
        and not accounts_limited
        and not failed_accounts
        and rpc_validation_ok
        and historical_state_read_ok
        and graph_error is None
        and block_pinning_supported is True
        and graph_block_number is not None
        and graph_block_number == rpc_block_number
    )
    return {
        "consistent_snapshot": consistent,
        "coverage_status": "COMPLETE" if consistent else "PARTIAL",
        "scan_complete": consistent,
    }


# ---------------- MAIN ----------------

def main():
    print("AAVE BNB LIQUIDATION CANDIDATE SCANNER")
    print("Mode: READ ONLY")

    discovery = fetch_accounts()
    if len(discovery) >= 8:
        (total_positions, accounts, graph_block_number, graph_timestamp,
         graph_error, pagination_complete, block_pinning_supported,
         positions_limit_reached) = discovery[:8]
    else:
        # Backward compatibility for test doubles and older integrations.
        total_positions, accounts = discovery[:2]
        graph_block_number = graph_timestamp = graph_error = None
        pagination_complete = False
        block_pinning_supported = None
        positions_limit_reached = False

    print("\nTotal positions:", total_positions)
    print("Unique accounts:", len(accounts))

    unique_accounts_found = len(accounts)
    accounts_limited = unique_accounts_found > MAX_ACCOUNTS

    accounts = accounts[:MAX_ACCOUNTS]
    print("Accounts selected for live validation:", len(accounts))

    w3 = Web3(Web3.HTTPProvider(RPC_URL, request_kwargs={
        "timeout": 30
    }))

    if not w3.is_connected():
        raise RuntimeError("RPC connection failed")

    if w3.eth.chain_id != 56:
        raise RuntimeError("Wrong network. Expected BNB Chain 56.")

    pool = w3.eth.contract(
        address=POOL_ADDRESS,
        abi=POOL_ABI
    )

    block_identifier = None
    initial_block = None
    final_block = None

    if FIXED_BLOCK_NUMBER is not None:
        block_identifier = FIXED_BLOCK_NUMBER
        initial_block = FIXED_BLOCK_NUMBER
        final_block = FIXED_BLOCK_NUMBER
        print("Fixed block number:", block_identifier)
    else:
        # ابتدا شماره بلوک از RPC خوانده شود و همان برای همه استفاده شود
        initial_block = w3.eth.block_number
        block_identifier = initial_block
        print("Initial snapshot block:", initial_block)

    rpc_validation_ok, rpc_validation_error = validate_historical_rpc(
        w3, block_identifier
    )

    results = []
    stats = {
        "success": 0,
        "failed": 0,
        "rpc_errors": 0,
        "total_retries": 0,
        "total_attempts": 0,
        "validation_errors": 0,
    }

    for index, account in enumerate(accounts, start=1):
        item = validate_account(
            pool, account, w3, block_identifier, initial_block
        )

        stats["total_retries"] += item["retry_count"]
        stats["total_attempts"] += item["attempts"]

        if item["status"] == "RPC ERROR":
            stats["rpc_errors"] += 1
            stats["failed"] += 1
        elif item["status"] == "VALIDATION ERROR":
            stats["failed"] += 1
            stats["validation_errors"] += 1
        else:
            stats["success"] += 1

        if item["status"] in (
            "LIQUIDATION CANDIDATE",
            "NEAR LIQUIDATION"
        ):
            print("\n***", item["status"], "***")
            print("Account:", account)
            print("Collateral USD:", item["collateral_usd"])
            print("Debt USD:", item["debt_usd"])
            print("Health Factor:", item["health_factor"])
            print("Block:", item["snapshot_block"])

        if item["error"]:
            print("Account error:", account, item["error"])

        results.append(item)

        if index % 25 == 0:
            print(
                "Validated:",
                index,
                "/",
                len(accounts)
            )

    if FIXED_BLOCK_NUMBER is None:
        # بعد از پایان اسکن، بلوک نهایی از RPC خوانده شود
        final_block = w3.eth.block_number
        print("Final block:", final_block)

    results.sort(
        key=lambda x: (
            x["health_factor"]
            if (x["health_factor"] is not None
                and is_valid_account_status(x["status"]))
            else 999999
        )
    )

    output = build_output(
        results, stats, total_positions, unique_accounts_found,
        len(accounts), initial_block, final_block
    )
    output.update({
        "graph_block_number": graph_block_number,
        "graph_timestamp": graph_timestamp,
        "graph_error": graph_error,
        "pagination_complete": pagination_complete,
        "block_pinning_supported": block_pinning_supported,
        "positions_limit_reached": positions_limit_reached,
        "accounts_limited": accounts_limited,
        "failed_accounts": [
            item["account"] for item in results
            if item["status"] in ("RPC ERROR", "VALIDATION ERROR")
        ],
        "validation_errors": stats["validation_errors"],
        "rpc_validation_ok": rpc_validation_ok,
        "rpc_validation_error": rpc_validation_error,
        "historical_state_read_ok": bool(results) and all(
            item["status"] not in ("RPC ERROR", "VALIDATION ERROR")
            and item["snapshot_block"] == block_identifier
            for item in results
        ),
    })
    output.update(evaluate_scan_completeness(
        pagination_complete=pagination_complete,
        positions_limit_reached=positions_limit_reached,
        accounts_limited=accounts_limited,
        failed_accounts=output["failed_accounts"],
        rpc_validation_ok=rpc_validation_ok,
        historical_state_read_ok=output["historical_state_read_ok"],
        graph_error=graph_error,
        block_pinning_supported=block_pinning_supported,
        graph_block_number=graph_block_number,
        rpc_block_number=initial_block,
    ))

    write_outputs(output, results)

    print("\n========== SCAN SUMMARY ==========")
    print("Positions fetched:", total_positions)
    print("Unique accounts found:", unique_accounts_found)
    print("Accounts selected:", len(accounts))
    print("Accounts validated (success):", stats["success"])
    print("Accounts failed:", stats["failed"])
    print("  - RPC errors:", stats["rpc_errors"])
    print("Total retries (sum of per-account retries):", stats["total_retries"])
    print("Total attempts (sum of per-account attempts):", stats["total_attempts"])
    print("Liquidation candidates:", output["candidates_count"])
    print("Near liquidation:", output["near_count"])
    print("Saved JSON:", OUTPUT_FILE)
    print("Saved CSV:", OUTPUT_CSV)
    print("READ-ONLY SCAN COMPLETED")


if __name__ == "__main__":
    main()
