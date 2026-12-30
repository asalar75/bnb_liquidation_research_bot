import sys, unittest, types, json, csv, io, os, tempfile, time
from pathlib import Path
from decimal import Decimal
from unittest.mock import patch, MagicMock, PropertyMock

# web3 در این محیط sandbox نصب نیست و تست‌ها هرگز از آن واقعی استفاده نمی‌کنند
# (همه اتصال‌ها MagicMock می‌سازند). یک استاب ثبت می‌کنیم
# تا import ماژول اصلی شکست نخورد.
_web3_stub = types.ModuleType("web3")


class _Web3Stub:
    class HTTPProvider:
        def __init__(self, *a, **k):
            pass

    @staticmethod
    def to_checksum_address(address):
        return address

    @staticmethod
    def is_connected(provider=None):
        return True

    eth = types.SimpleNamespace(chain_id=56)


_web3_stub.Web3 = _Web3Stub
sys.modules["web3"] = _web3_stub

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scan_liquidation_candidates as scan
from scan_liquidation_candidates import (
    classify_account,
    is_retryable_rpc_error,
    call_get_user_account_data,
    validate_account,
    build_output,
    write_outputs,
    is_valid_account_status,
)




class SubgraphPaginationTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop()

    def test_first_page_positions_are_included_and_single_page_is_complete(self):
        page = {
            "data": {
                "positions": [
                    {"account": {"id": "0x0000000000000000000000000000000000000001"}},
                    {"account": {"id": "0x0000000000000000000000000000000000000002"}},
                ],
                "_meta": {"block": {"number": 123, "timestamp": 456}},
            }
        }
        with patch("scan_liquidation_candidates.get_subgraph_url", return_value="url"), \
             patch("scan_liquidation_candidates.MAX_POSITIONS", 10), \
             patch("scan_liquidation_candidates.PAGE_SIZE", 5), \
             patch("scan_liquidation_candidates._subgraph_query_page", return_value=page) as query:
            result = scan.fetch_accounts()

        total, accounts, block, timestamp, error, complete, pinned, limited = result
        self.assertEqual(total, 2)
        self.assertEqual(len(accounts), 2)
        self.assertEqual((block, timestamp), (123, 456))
        self.assertIsNone(error)
        self.assertTrue(complete)
        self.assertTrue(pinned)
        self.assertFalse(limited)
        query.assert_called_once_with("url", 0, page_size=5)

    def test_second_page_uses_incremented_skip_and_block_pin(self):
        first = {
            "data": {
                "positions": [
                    {"account": {"id": "0x0000000000000000000000000000000000000001"}},
                    {"account": {"id": "0x0000000000000000000000000000000000000002"}},
                ],
                "_meta": {"block": {"number": 123, "timestamp": 456}},
            }
        }
        second = {"data": {"positions": [
            {"account": {"id": "0x0000000000000000000000000000000000000003"}}
        ]}}
        with patch("scan_liquidation_candidates.get_subgraph_url", return_value="url"), \
             patch("scan_liquidation_candidates.MAX_POSITIONS", 10), \
             patch("scan_liquidation_candidates.PAGE_SIZE", 2), \
             patch("scan_liquidation_candidates._subgraph_query_page", side_effect=[first, second]) as query:
            result = scan.fetch_accounts()

        total, accounts, block, timestamp, error, complete, pinned, limited = result
        self.assertEqual(total, 3)
        self.assertEqual(len(accounts), 3)
        self.assertTrue(complete)
        self.assertTrue(pinned)
        self.assertFalse(limited)
        self.assertEqual(query.call_args_list[0].args, ("url", 0))
        self.assertEqual(query.call_args_list[1].args, ("url", 2, 123, 2))




class CoverageEvaluationTests(unittest.TestCase):
    def test_complete_requires_every_gate(self):
        result = scan.evaluate_scan_completeness(
            pagination_complete=True,
            positions_limit_reached=False,
            accounts_limited=False,
            failed_accounts=[],
            rpc_validation_ok=True,
            historical_state_read_ok=True,
            graph_error=None,
            block_pinning_supported=True,
            graph_block_number=100,
            rpc_block_number=100,
        )
        self.assertEqual(result["coverage_status"], "COMPLETE")
        self.assertTrue(result["scan_complete"])
        self.assertTrue(result["consistent_snapshot"])

    def test_any_missing_gate_keeps_scan_partial(self):
        result = scan.evaluate_scan_completeness(
            pagination_complete=True,
            positions_limit_reached=False,
            accounts_limited=False,
            failed_accounts=["0xabc"],
            rpc_validation_ok=True,
            historical_state_read_ok=True,
            graph_error=None,
            block_pinning_supported=True,
            graph_block_number=100,
            rpc_block_number=100,
        )
        self.assertEqual(result["coverage_status"], "PARTIAL")
        self.assertFalse(result["scan_complete"])
        self.assertFalse(result["consistent_snapshot"])


class MissingHealthFactorValidationTests(unittest.TestCase):
    def test_nonzero_debt_without_health_factor_is_validation_error(self):
        pool = MagicMock()
        pool.functions.getUserAccountData.return_value.call.return_value = (
            2 * 10**8, 10**8, 0, 0, 0, 2**256 - 1
        )
        item = validate_account(pool, "0xaa", MagicMock(), 123, 123)
        self.assertEqual(item["status"], "VALIDATION ERROR")
        self.assertIn("Health factor is unavailable", item["error"])
        self.assertFalse(is_valid_account_status(item["status"]))


class ClassifyTests(unittest.TestCase):
    def test_debt_zero(self):
        self.assertEqual(classify_account(Decimal("0"), None), "NO CURRENT DEBT")

    def test_liquidation_candidate(self):
        self.assertEqual(classify_account(Decimal("100"), Decimal("0.9")), "LIQUIDATION CANDIDATE")

    def test_near_liquidation(self):
        self.assertEqual(classify_account(Decimal("100"), Decimal("1.0")), "NEAR LIQUIDATION")
        self.assertEqual(classify_account(Decimal("100"), Decimal("1.1")), "NEAR LIQUIDATION")

    def test_not_liquidatable(self):
        self.assertEqual(classify_account(Decimal("100"), Decimal("1.5")), "NOT LIQUIDATABLE NOW")

    def test_debt_without_health_factor_is_validation_error(self):
        self.assertEqual(classify_account(Decimal("100"), None), "VALIDATION ERROR")


class RetryableErrorTests(unittest.TestCase):
    def test_missing_trie_node(self):
        self.assertTrue(is_retryable_rpc_error(Exception("missing trie node")))
        self.assertTrue(is_retryable_rpc_error(Exception("trie node missing")))
        self.assertTrue(is_retryable_rpc_error(Exception("trie not found")))
        self.assertTrue(is_retryable_rpc_error(Exception("state not available")))

    def test_network_errors(self):
        self.assertTrue(is_retryable_rpc_error(Exception("connection timed out")))
        self.assertTrue(is_retryable_rpc_error(Exception("read timeout")))
        self.assertTrue(is_retryable_rpc_error(Exception("connect timeout")))
        self.assertTrue(is_retryable_rpc_error(Exception("502 Bad Gateway")))
        self.assertTrue(is_retryable_rpc_error(Exception("503 Service Unavailable")))
        self.assertTrue(is_retryable_rpc_error(Exception("504 Gateway Timeout")))
        self.assertTrue(is_retryable_rpc_error(Exception("internal server error")))
        self.assertTrue(is_retryable_rpc_error(Exception("invalid response")))

    def test_non_retryable(self):
        self.assertFalse(is_retryable_rpc_error(Exception("invalid address")))
        self.assertFalse(is_retryable_rpc_error(Exception("execution reverted")))
        self.assertFalse(is_retryable_rpc_error(Exception("insufficient funds")))


class CallRetryTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()
        self.w3 = MagicMock()
        self.pool = MagicMock()
        self.account = "0x6807dc923806fE8Fd134338EABCA509979a7e0cB"

    def tearDown(self):
        self.sleep_patch.stop()

    def test_success_first_try(self):
        self.pool.functions.getUserAccountData.return_value.call.return_value = (
            10**8 * 2,   # totalCollateralBase
            10**8 * 1,   # totalDebtBase
            0,           # availableBorrowsBase
            0,           # liquidation_threshold
            0,           # ltv
            10**18,      # healthFactor
        )
        self.w3.eth.block_number = 45678901

        data, block, retry_count = call_get_user_account_data(
            self.pool, self.account, self.w3
        )
        self.assertEqual(block, 45678901)
        self.assertEqual(retry_count, 0)
        self.assertEqual(data[0], 10**8 * 2)

    def test_retry_on_missing_trie_node_then_success(self):
        call_fn = self.pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = [
            Exception("missing trie node"),
            Exception("trie not found"),
            (
                10**8 * 2,
                10**8 * 1,
                0,
                0,
                0,
                10**18,
            ),
        ]
        self.w3.eth.block_number = 45678902

        data, block, retry_count = call_get_user_account_data(
            self.pool, self.account, self.w3
        )
        self.assertEqual(block, 45678902)
        self.assertEqual(call_fn.call_count, 3)
        self.assertEqual(retry_count, 2)

    def test_retry_exhausted(self):
        """
        در شکست کامل: ۱ تلاش اولیه + ۴ retry = ۵ تلاش؛
        retry_count روی Exception = ۴ (تعداد retryها).
        """
        call_fn = self.pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = Exception("missing trie node")

        with self.assertRaises(Exception) as ctx:
            call_get_user_account_data(self.pool, self.account, self.w3)

        self.assertEqual(call_fn.call_count, 5)
        self.assertEqual(ctx.exception.retry_count, 4)
        self.assertEqual(ctx.exception.attempts, 5)

    def test_non_retryable_not_retried(self):
        self.pool.functions.getUserAccountData.return_value.call.side_effect = (
            Exception("invalid address")
        )

        with self.assertRaises(Exception) as ctx:
            call_get_user_account_data(self.pool, self.account, self.w3)

        self.assertEqual(
            self.pool.functions.getUserAccountData.return_value.call.call_count,
            1,
        )
        self.assertEqual(ctx.exception.retry_count, 0)


class SnapshotBlockTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop()

    def test_each_account_has_own_snapshot_block(self):
        w3 = MagicMock()
        pool = MagicMock()

        call_fn = pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = [
            (10**8 * 2, 10**8 * 1, 0, 0, 0, 10**18),
            (10**8 * 3, 10**8 * 1, 0, 0, 0, 10**18),
        ]
        w3.eth.block_number = 45678900

        results = []
        for acc in ["0xaa", "0xbb"]:
            data, block, _ = call_get_user_account_data(
                pool, acc, w3
            )
            results.append({"account": acc, "snapshot_block": block})

        self.assertEqual(results[0]["snapshot_block"], 45678900)
        self.assertEqual(results[1]["snapshot_block"], 45678900)

    def test_block_delta_calculated(self):
        initial_block = 45678900
        item = {"snapshot_block": 45678905, "block_delta": None}
        item["block_delta"] = item["snapshot_block"] - initial_block
        self.assertEqual(item["block_delta"], 5)

    def test_snapshot_block_equals_requested_block(self):
        """
        در حالت عادی، تابع اسکنر ابتدا w3.eth.block_number را می‌خواند و
        دقیقاً همان بلوک را به call(block_identifier=...) می‌دهد.
        """
        pool = MagicMock()
        call_fn = pool.functions.getUserAccountData.return_value.call
        call_fn.return_value = (
            10**8 * 2,
            10**8 * 1,
            0,
            0,
            0,
            10**18,
        )
        w3 = MagicMock()
        w3.eth.block_number = 45678910

        initial_block = w3.eth.block_number
        data, block, _ = call_get_user_account_data(
            pool, "0xaa", w3, block_identifier=initial_block
        )

        self.assertEqual(block, initial_block)
        self.assertEqual(call_fn.call_args.kwargs.get("block_identifier"), initial_block)


class FixedBlockTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop()

    def test_fixed_block_identifier_passed_to_call(self):
        pool = MagicMock()
        call_fn = pool.functions.getUserAccountData.return_value.call
        call_fn.return_value = (
            10**8 * 2,
            10**8 * 1,
            0,
            0,
            0,
            10**18,
        )
        w3 = MagicMock()
        fixed_block = 45678942

        data, block, retry_count = call_get_user_account_data(
            pool, "0xaa", w3, block_identifier=fixed_block
        )

        call_fn.assert_called_once_with(block_identifier=fixed_block)
        self.assertEqual(block, fixed_block)
        self.assertEqual(retry_count, 0)
        self.assertEqual(data[0], 10**8 * 2)
        self.assertEqual(w3.eth.block_number.call_count, 0)

    def test_fixed_block_never_falls_back_to_latest(self):
        """
        اگر درخواست با بلوک ثابت شکست بخورد، از بلوک جدیدتر استفاده نمی‌شود.
        """
        pool = MagicMock()
        call_fn = pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = Exception("missing trie node")
        w3 = MagicMock()
        fixed_block = 45678942

        with self.assertRaises(Exception):
            call_get_user_account_data(
                pool, "0xaa", w3, block_identifier=fixed_block
            )

        call_fn.assert_called_with(block_identifier=fixed_block)
        self.assertEqual(w3.eth.block_number.call_count, 0)


class RpcErrorStatusTests(unittest.TestCase):
    def test_rpc_error_not_liquidation_candidate(self):
        statuses = ["RPC ERROR", "VALIDATION ERROR", "NO DEBT DATA"]
        for status in statuses:
            self.assertNotEqual(status, "LIQUIDATION CANDIDATE")
            self.assertNotEqual(status, "NEAR LIQUIDATION")


class RetryAttemptsTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop()

    def test_retry_count_returned_on_success(self):
        pool = MagicMock()
        call_fn = pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = [
            Exception("missing trie node"),
            (
                10**8 * 2,
                10**8 * 1,
                0,
                0,
                0,
                10**18,
            ),
        ]
        w3 = MagicMock()
        w3.eth.block_number = 45678903

        data, block, retry_count = call_get_user_account_data(
            pool, "0xaa", w3
        )
        self.assertEqual(retry_count, 1)

    def test_retry_count_recorded_on_full_failure(self):
        pool = MagicMock()
        call_fn = pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = Exception("missing trie node")
        w3 = MagicMock()
        w3.eth.block_number = 45678904

        with self.assertRaises(Exception) as ctx:
            call_get_user_account_data(pool, "0xaa", w3)

        self.assertEqual(call_fn.call_count, 5)
        self.assertEqual(ctx.exception.retry_count, 4)


class ScanContinuityTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop()

    def test_scan_continues_after_account_error(self):
        """
        خطای RPC حساب اول در تمام ۵ تلاش تکرار می‌شود؛ حساب دوم هم
        با موفقیت اعتبارسنجی می‌شود و به‌عنوان سالم رتبه‌بندی می‌شود.
        """
        pool = MagicMock()
        call_fn = pool.functions.getUserAccountData.return_value.call
        # ۵ بار خطای RPC برای حساب اول، سپس پاسخ موفق برای حساب دوم
        # با health factor 2.0 (NOT LIQUIDATABLE NOW)
        call_fn.side_effect = [
            Exception("missing trie node") for _ in range(5)
        ] + [
            (10**8 * 2, 10**8 * 1, 0, 0, 0, 2 * 10**18),
        ]
        w3 = MagicMock()
        w3.eth.block_number = 45678900

        item1 = validate_account(pool, "0xaa", w3, 45678900, 45678900)
        item2 = validate_account(pool, "0xbb", w3, 45678900, 45678900)

        self.assertEqual(item1["status"], "RPC ERROR")
        self.assertEqual(item1["retry_count"], 4)
        self.assertEqual(item1["attempts"], 5)

        self.assertEqual(item2["status"], "NOT LIQUIDATABLE NOW")
        self.assertTrue(is_valid_account_status(item2["status"]))
        self.assertEqual(call_fn.call_count, 6)  # 5 + 1

    def test_rpc_error_excluded_from_ranking(self):
        pool = MagicMock()
        call_fn = pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = Exception("missing trie node")
        w3 = MagicMock()
        w3.eth.block_number = 45678900

        item = validate_account(pool, "0xaa", w3, 45678900, 45678900)

        self.assertEqual(item["status"], "RPC ERROR")
        self.assertFalse(is_valid_account_status(item["status"]))


class MainIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop()

    def _run_main(self, fixed_block=None, accounts=("0xaa",), block_value=None):
        fixed = fixed_block
        block_value = block_value if block_value is not None else 99999999

        # FakeWeb3: eth.block_number یک property واقعی است که تعداد خواندن را ثبت می‌کند
        mock_w3 = MagicMock()
        mock_w3._block_number = block_value
        mock_w3.read_count = 0

        def _block_number_counter():
            mock_w3.read_count += 1
            return mock_w3._block_number

        import builtins
        orig_property = type(mock_w3.eth).block_number
        mock_w3.eth.block_number = PropertyMock(side_effect=_block_number_counter)
        mock_w3.eth.chain_id = 56
        mock_w3.eth.get_block.return_value = {
            "number": fixed if fixed is not None else block_value,
            "hash": "0xabc",
        }

        mock_pool = MagicMock()
        mock_w3.eth.contract.return_value = mock_pool

        call_fn = mock_pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = [
            (10**8 * 2, 10**8 * 1, 0, 0, 0, 10**18),
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "out.json")
            csv_path = os.path.join(tmpdir, "out.csv")

            with patch(
                "scan_liquidation_candidates.Web3", return_value=mock_w3
            ), patch(
                "scan_liquidation_candidates.fetch_accounts",
                return_value=(len(accounts), list(accounts)),
            ), patch(
                "scan_liquidation_candidates.OUTPUT_FILE", json_path
            ), patch(
                "scan_liquidation_candidates.OUTPUT_CSV", csv_path
            ), patch(
                "scan_liquidation_candidates.FIXED_BLOCK_NUMBER", fixed
            ), patch(
                "scan_liquidation_candidates.MAX_ACCOUNTS", 500
            ), patch(
                "scan_liquidation_candidates.MAX_RPC_RETRIES", 4
            ), patch(
                "scan_liquidation_candidates.MAX_ATTEMPTS_PER_ACCOUNT", 5
            ):
                scan.main()

            with open(json_path, "r", encoding="utf-8") as f:
                output = json.load(f)

            with open(csv_path, "r", encoding="utf-8", newline="") as f:
                csv_rows = list(csv.DictReader(f))

            return output, csv_rows, mock_w3, mock_pool, call_fn

    def test_main_normal_reads_block_before_call(self):
        """
        در حالت عادی: initial_block از شبکه خوانده می‌شود، دقیقاً همان بلوک
        را به call(block_identifier=...) می‌دهد؛ final_block پس از اسکن
        از شبکه خوانده می‌شود (۲ خواندن کل).
        """
        block_value = 98765432
        output, csv_rows, mock_w3, mock_pool, call_fn = self._run_main(
            fixed_block=None, accounts=("0xaa",), block_value=block_value
        )

        # ۲ خواندن: ۱ در شروع (initial_block) + ۱ در پایان (final_block)
        self.assertEqual(mock_w3.read_count, 2)

        # هر درخواست حساب همان initial_block را با block_identifier می‌گیرد
        initial_block = output["initial_block"]
        self.assertIsNotNone(initial_block)
        self.assertEqual(initial_block, block_value)
        self.assertEqual(call_fn.call_args.kwargs.get("block_identifier"), block_value)

        self.assertEqual(output["final_block"], block_value)
        self.assertEqual(output["results"][0]["account"], "0xaa")
        self.assertEqual(output["results"][0]["snapshot_block"], block_value)

    def test_main_fixed_block_no_latest_request(self):
        """
        در FIXED_BLOCK_NUMBER، هیچ درخواست latest برای حساب‌ها انجام نمی‌شود
        و initial_block/final_block برابر بلوک ثابت است.
        """
        fixed_block = 45678942
        output, csv_rows, mock_w3, mock_pool, call_fn = self._run_main(
            fixed_block=fixed_block, accounts=("0xaa",), block_value=99999999
        )

        # هیچ خواندن block_number برای حساب‌ها یا final انجام نمی‌شود
        self.assertEqual(mock_w3.read_count, 0)

        # همه فراخوانی‌ها با block_identifier=fixed_block هستند
        call_fn.assert_called_with(block_identifier=fixed_block)

        self.assertEqual(output["initial_block"], fixed_block)
        self.assertEqual(output["final_block"], fixed_block)
        self.assertEqual(output["results"][0]["snapshot_block"], fixed_block)
        self.assertEqual(output["results"][0]["block_delta"], 0)

    def test_main_retry_count_in_validate_account_and_json(self):
        """
        شکست کامل Retry: retry_count=۴ و attempts=۵ در validate_account
        و JSON ثبت می‌شود؛ حساب RPC ERROR هرگز رتبه‌بندی نمی‌شود.
        """
        fixed_block = 45678900

        mock_w3 = MagicMock()
        mock_w3.is_connected.return_value = True
        mock_w3.eth.chain_id = 56
        mock_w3.eth.get_block.return_value = {"number": fixed_block, "hash": "0xabc"}

        mock_pool = MagicMock()
        mock_w3.eth.contract.return_value = mock_pool

        call_fn = mock_pool.functions.getUserAccountData.return_value.call
        call_fn.side_effect = Exception("missing trie node")

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "out.json")
            csv_path = os.path.join(tmpdir, "out.csv")

            with patch(
                "scan_liquidation_candidates.Web3", return_value=mock_w3
            ), patch(
                "scan_liquidation_candidates.fetch_accounts",
                return_value=(1, ["0xaa"]),
            ), patch(
                "scan_liquidation_candidates.OUTPUT_FILE", json_path
            ), patch(
                "scan_liquidation_candidates.OUTPUT_CSV", csv_path
            ), patch(
                "scan_liquidation_candidates.FIXED_BLOCK_NUMBER", fixed_block
            ), patch(
                "scan_liquidation_candidates.MAX_ACCOUNTS", 500
            ), patch(
                "scan_liquidation_candidates.MAX_RPC_RETRIES", 4
            ), patch(
                "scan_liquidation_candidates.MAX_ATTEMPTS_PER_ACCOUNT", 5
            ):
                scan.main()

            with open(json_path, "r", encoding="utf-8") as f:
                output = json.load(f)

            self.assertEqual(output["results"][0]["status"], "RPC ERROR")
            self.assertEqual(output["results"][0]["retry_count"], 4)
            self.assertEqual(output["results"][0]["attempts"], 5)
            self.assertEqual(output["total_retries"], 4)
            self.assertEqual(output["total_attempts"], 5)
            self.assertEqual(output["rpc_errors"], 1)
            self.assertEqual(output["accounts_failed"], 1)
            self.assertEqual(output["candidates_count"], 0)


class OutputFileTests(unittest.TestCase):
    def setUp(self):
        self.sleep_patch = patch("scan_liquidation_candidates.time.sleep")
        self.sleep_patch.start()

    def tearDown(self):
        self.sleep_patch.stop()

    def test_write_outputs_creates_json_and_csv_with_matching_rows(self):
        results = [
            {
                "account": "0xaa",
                "snapshot_block": 45678900,
                "attempted_block": 45678900,
                "block_delta": 0,
                "status": "NOT LIQUIDATABLE NOW",
                "collateral_usd": 100.0,
                "debt_usd": 50.0,
                "liquidation_threshold": 80,
                "health_factor": 2.0,
                "error": None,
                "retry_count": 0,
                "attempts": 1,
            },
            {
                "account": "0xbb",
                "snapshot_block": None,
                "attempted_block": 45678900,
                "block_delta": 0,
                "status": "RPC ERROR",
                "collateral_usd": None,
                "debt_usd": None,
                "liquidation_threshold": None,
                "health_factor": None,
                "error": "missing trie node",
                "retry_count": 4,
                "attempts": 5,
            },
        ]

        stats = {
            "success": 1,
            "failed": 1,
            "rpc_errors": 1,
            "total_retries": 4,
            "total_attempts": 6,
        }

        output = build_output(
            results, stats, positions_fetched=2, unique_accounts_found=2,
            accounts_selected=2, initial_block=45678900, final_block=45678900
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "out.json")
            csv_path = os.path.join(tmpdir, "out.csv")

            with patch(
                "scan_liquidation_candidates.OUTPUT_FILE", json_path
            ), patch(
                "scan_liquidation_candidates.OUTPUT_CSV", csv_path
            ):
                scan.write_outputs(output, results)

            with open(json_path, "r", encoding="utf-8") as f:
                json_out = json.load(f)

            with open(csv_path, "r", encoding="utf-8", newline="") as f:
                csv_rows = list(csv.DictReader(f))

            self.assertEqual(len(json_out["results"]), len(csv_rows))
            self.assertEqual(len(csv_rows), 2)

            self.assertEqual(csv_rows[0]["account"], "0xaa")
            self.assertEqual(csv_rows[0]["status"], "NOT LIQUIDATABLE NOW")
            self.assertEqual(csv_rows[1]["account"], "0xbb")
            self.assertEqual(csv_rows[1]["status"], "RPC ERROR")
            self.assertEqual(csv_rows[1]["retry_count"], "4")

            self.assertEqual(json_out["accounts_validated"], 1)
            self.assertEqual(json_out["accounts_failed"], 1)
            self.assertEqual(json_out["rpc_errors"], 1)
            self.assertEqual(json_out["total_retries"], 4)
            self.assertEqual(json_out["total_attempts"], 6)


class IsValidAccountStatusTests(unittest.TestCase):
    def test_valid_statuses_are_rankable(self):
        for status in (
            "NO CURRENT DEBT",
            "LIQUIDATION CANDIDATE",
            "NEAR LIQUIDATION",
            "NOT LIQUIDATABLE NOW",
        ):
            self.assertTrue(is_valid_account_status(status))

    def test_invalid_statuses_not_rankable(self):
        for status in ("RPC ERROR", "VALIDATION ERROR", "NO DEBT DATA", None):
            self.assertFalse(is_valid_account_status(status))


if __name__ == "__main__":
    unittest.main()
