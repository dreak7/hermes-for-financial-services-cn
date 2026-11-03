import importlib.util
import json
from pathlib import Path
from unittest.mock import patch
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ifind_official_capabilities", ROOT / "mcp-servers/ifind-mcp/server.py")
ifind = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ifind)


class OfficialCapabilityTests(unittest.TestCase):
    def test_official_v15_endpoints_replace_unconfirmed_combined_endpoint(self):
        self.assertNotIn("finance", ifind.SERVER_URLS)
        self.assertEqual(ifind.SERVER_URLS["future"], f"{ifind.BASE_URL}/hexin-ifind-ds-futures-mcp")
        self.assertEqual(ifind.SERVER_URLS["enterprise"], f"{ifind.BASE_URL}/kuaicha-enterprise-mcp")
        self.assertEqual(ifind.SERVER_URLS["law"], f"{ifind.BASE_URL}/hexin-law-mcp")

    def test_new_tools_route_to_official_names(self):
        cases = [
            (ifind.ifind_get_stock_performance, ("茅台近5日涨跌幅",), "stock", "get_stock_performance"),
            (ifind.ifind_stock_highfreq_quotes, ("贵州茅台", "最新价", "real_time"), "stock", "stock_highfreq_quotes"),
            (ifind.ifind_fund_highfreq_quotes, ("516850", "最新价", "real_time"), "fund", "fund_highfreq_quotes"),
            (ifind.ifind_bond_highfreq_quotes, ("24附息国债25", "最新价", "real_time"), "bond", "bond_highfreq_quotes"),
            (ifind.ifind_index_highfreq_quotes, ("沪深300", "最新价", "real_time"), "index", "index_highfreq_quotes"),
            (ifind.ifind_future_profile, ("螺纹钢2605的保证金率",), "future", "future_profile"),
            (ifind.ifind_future_quotes, ("沪铜主力近5日持仓量",), "future", "future_quotes"),
            (ifind.ifind_kuaicha_tool_discover, ("企业股东信息",), "enterprise", "kuaicha_tool_discover"),
            (ifind.ifind_kuaicha_tool_call, ("basic_get_enterprise_associate", '{"query":"茅台"}'), "enterprise", "kuaicha_tool_call"),
            (ifind.ifind_case_search, (["股东出资纠纷", "瑕疵出资责任"],), "law", "case_search"),
            (ifind.ifind_case_browser, ("(2024)京01民初123号",), "law", "case_browser"),
            (ifind.ifind_legal_article_search, ("合同解除",), "law", "legal_article_search"),
            (ifind.ifind_law_content_visit, ("law-id", "提取违约责任"), "law", "law_content_visit"),
            (ifind.ifind_webpage_search, ("最高人民法院司法解释",), "law", "webpage_search"),
            (ifind.ifind_webpage_visit, ("https://court.gov.cn/example", "核实发布时间"), "law", "webpage_visit"),
        ]
        for function, args, server_type, tool_name in cases:
            with self.subTest(tool=tool_name), patch.object(ifind, "_call_ifind", return_value="{}") as call:
                function(*args)
                self.assertEqual(call.call_args.args[:2], (server_type, tool_name))

    def test_highfreq_validation_blocks_invalid_requests_before_upstream(self):
        invalid = [
            ("贵州茅台", "最新价", "daily", 1),
            ("贵州茅台", "最新价", "highfreq", 2),
            (",".join(str(i) for i in range(11)), "最新价", "real_time", 1),
            ("贵州茅台", ",".join(f"指标{i}" for i in range(11)), "real_time", 1),
        ]
        for args in invalid:
            with self.subTest(args=args), patch.object(ifind, "_call_ifind") as call:
                result = json.loads(ifind.ifind_stock_highfreq_quotes(*args))
                self.assertIn("error", result)
                call.assert_not_called()

    def test_recursive_and_enterprise_json_validation_fail_closed(self):
        with patch.object(ifind, "AUTH_TOKEN", "token"), patch.object(ifind, "_post") as post:
            blocked = json.loads(ifind._call_ifind("law", "case_search", {"query": ["x"], "__proto__": {}}))
            invalid_number = json.loads(ifind._call_ifind("law", "case_search", {"query": ["x"], "size": float("nan")}))
            malformed = json.loads(ifind.ifind_kuaicha_tool_call("tool-id", "not-json"))
        self.assertIn("error", blocked)
        self.assertIn("error", invalid_number)
        self.assertIn("error", malformed)
        post.assert_not_called()

    def test_agent_name_is_forwarded_without_exposing_token(self):
        with patch.object(ifind, "AGENT_NAME", "Hermes Agent"):
            headers = ifind._headers()
        self.assertEqual(headers["User-Agent"], "Hermes Agent")

    def test_case_search_requires_two_or_three_nonempty_queries(self):
        for query in ([], ["只有一组"], ["一", "二", "三", "四"], ["有效", "  "]):
            with self.subTest(query=query), patch.object(ifind, "_call_ifind") as call:
                result = json.loads(ifind.ifind_case_search(query))
                self.assertIn("error", result)
                call.assert_not_called()

    def test_market_data_routes_realtime_and_daily_performance_to_new_tools(self):
        text = (ROOT / "vertical-plugins/china-finance/skills/china-market-data/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("股票行情快照（实时行情） | `wind_get_stock_price_indicators` | `ifind_stock_highfreq_quotes`", text)
        self.assertIn("股票K线（OHLCV历史） | `wind_get_stock_kline` | `ifind_get_stock_performance`", text)
        self.assertIn("股票技术指标 | `wind_get_stock_technicals` | `ifind_get_stock_performance`", text)


if __name__ == "__main__":
    unittest.main()
