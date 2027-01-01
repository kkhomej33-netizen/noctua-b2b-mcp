"""Noctua B2B MCP Server v2.3.0 全链路协议、九舰工具、26 个 Public Task 与 Schema 精确校验测试套件。"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import threading
import tomllib
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

# 确保可直接导入同目录的 server.py 模块
ROOT_DIR = pathlib.Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT_DIR.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import server  # 动态路径加载本地 MCP 服务端模块

LEGACY_SIX_TOOLS = {
    "search_ats_jobs",
    "discover_ecommerce_store_leads",
    "extract_app_reviews_and_churn_leads",
    "search_workday_jobs",
    "search_sec_edgar_funding",
    "search_yc_startups",
}

LEGACY_EIGHT_TOOLS = LEGACY_SIX_TOOLS | {
    "monitor_google_ads_transparency",
    "monitor_app_store_reviews",
}

EXPECTED_TOOLS = LEGACY_EIGHT_TOOLS | {
    "monitor_youtube_channels_comments",
}

EXPECTED_PROMPTS = {
    "competitor-churn-displacement",
    "agency-missing-pixel-pitch",
    "fortune500-workday-hiring-radar",
    "multi-ats-ai-hiring-signals",
    "sec-form-d-funding-radar",
    "yc-hiring-startups-outbound",
    "audit_competitor_google_ads",
    "triage_app_store_churn_reviews",
    "hunt_youtube_buyer_intent_leads",
}

EXPECTED_PUBLIC_TASK_IDS = {
    # 旧 6 舰 14 个 Public Tasks（严格向后兼容）
    "yxkgu8aDOlY6gXaKd",
    "wJvPMNDc8Ncijaaea",
    "CpUByk7LXEMkkZKy6",
    "WgYmzShX64H9SRVUw",
    "250LYC2dPGH4HBhzM",
    "oHeedyzHB5gmFWMhK",
    "lcfsQTh9dUzu2XxcJ",
    "fhCl4KzD8v3z8lKDb",
    "sSygyUqBdXLqwc9sr",
    "kDsUzut8zpTpCwg8E",
    "8kvfgzYhll3hq45fk",
    "wA35NC9DNszANfB0R",
    "CMIO9N4LDO5y97JWn",
    "qsdg44hytsyiAQbHu",
    # 双新舰 8 个 Public Tasks（v2.2 严格向后兼容）
    "LJrK34ihSRP4vanee",
    "M5W1Yqc1eBkfUCd0E",
    "03KG4lhBHjAr6US9l",
    "fPE2gZDREhTiUbjEw",
    "GsoQuPyvJzrVSVoDl",
    "JG6D9qG0VCrRzFr8k",
    "mTlVacnNV8Uep6T9T",
    "Gb95CWE9iOrreyQwn",
    # YouTube 第 9 舰 4 个 Public Tasks（v2.3 纯增量追加）
    "W9xxF2J1ayrCVdPX2",
    "v3ZA54eDdb7UfzigW",
    "RZbK8avvX4ZflSmh4",
    "oU4oy8baCYaGz1zML",
}


def test_initialize_ping_and_nine_tools() -> None:
    """验证 initialize 握手、ping、通知静默与全部 9 个 MCP 工具声明（含旧 8 工具 100% 向后兼容）。"""
    init_resp = server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-03-26"},
        }
    )
    assert init_resp is not None
    assert init_resp["result"]["protocolVersion"] == "2025-03-26"
    assert init_resp["result"]["serverInfo"]["version"] == "2.3.0"

    ping_resp = server.handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert ping_resp == {"jsonrpc": "2.0", "id": 2, "result": {}}

    # 通知消息无 id，不应返回响应
    assert server.handle_rpc_request({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    tools_resp = server.handle_rpc_request({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    assert tools_resp is not None
    tools = tools_resp["result"]["tools"]
    assert len(tools) == 9
    by_name = {t["name"]: t for t in tools}
    assert LEGACY_EIGHT_TOOLS <= set(by_name)
    assert set(by_name) == EXPECTED_TOOLS

    # 校验所有工具具备只读安全注解
    for tool in tools:
        ann = tool["annotations"]
        assert ann["readOnlyHint"] is True
        assert ann["destructiveHint"] is False

    # 校验第 2 舰仍维持 68,100+ 活跃独立站口径（不破坏 Cognizant 引用）
    store_desc = by_name["discover_ecommerce_store_leads"]["description"]
    assert "68,100+" in store_desc
    assert "53,259" in store_desc and "14,854" in store_desc


def test_sec_edgar_and_yc_exact_input_schemas() -> None:
    """精确校验第 5 舰 search_sec_edgar_funding 与第 6 舰 search_yc_startups 入参 Schema 与源 Actor 对齐。"""
    tools_resp = server.handle_rpc_request({"jsonrpc": "2.0", "id": 4, "method": "tools/list"})
    assert tools_resp is not None
    by_name = {t["name"]: t for t in tools_resp["result"]["tools"]}

    # 1. 第 5 舰 SEC EDGAR 核心字段、类型、枚举与默认值校验
    sec_props = by_name["search_sec_edgar_funding"]["inputSchema"]["properties"]
    sec_required_keys = {
        "mode",
        "searchQuery",
        "daysBack",
        "minOfferingAmount",
        "maxOfferingAmount",
        "excludePooledFunds",
        "enrichCompanyWebsite",
        "companies",
        "filingTypes",
        "maxResults",
    }
    assert sec_required_keys <= set(sec_props)
    assert sec_props["mode"]["enum"] == ["form_d_leads", "company_filings"]
    assert sec_props["mode"]["default"] == "form_d_leads"
    assert sec_props["daysBack"]["default"] == 0
    assert sec_props["daysBack"]["minimum"] == 0 and sec_props["daysBack"]["maximum"] == 365
    assert sec_props["minOfferingAmount"]["type"] == "integer"
    assert sec_props["maxOfferingAmount"]["type"] == "integer"
    assert sec_props["excludePooledFunds"]["default"] is False
    assert sec_props["enrichCompanyWebsite"]["default"] is False
    assert sec_props["companies"]["type"] == "array"
    assert sec_props["filingTypes"]["default"] == ["10-K", "10-Q", "8-K", "S-1"]
    assert sec_props["maxResults"]["minimum"] == 1 and sec_props["maxResults"]["maximum"] == 10000

    # 2. 第 6 舰 YC Startups 核心字段、类型、枚举与默认值校验
    yc_props = by_name["search_yc_startups"]["inputSchema"]["properties"]
    yc_required_keys = {
        "batches",
        "industries",
        "tags",
        "searchQuery",
        "status",
        "onlyHiring",
        "onlyTopCompanies",
        "minTeamSize",
        "regions",
        "enrichWebsiteAndContacts",
        "maxResults",
    }
    assert yc_required_keys <= set(yc_props)
    assert yc_props["batches"]["type"] == "array"
    assert yc_props["industries"]["type"] == "array"
    assert yc_props["tags"]["type"] == "array"
    assert yc_props["status"]["enum"] == ["Active", "Acquired", "Public", "Inactive", "Any"]
    assert yc_props["status"]["default"] == "Active"
    assert yc_props["onlyHiring"]["default"] is False
    assert yc_props["onlyTopCompanies"]["default"] is False
    assert yc_props["minTeamSize"]["minimum"] == 0 and yc_props["minTeamSize"]["maximum"] == 100000
    assert yc_props["regions"]["type"] == "array"
    assert yc_props["enrichWebsiteAndContacts"]["default"] is True
    assert yc_props["maxResults"]["minimum"] == 1 and yc_props["maxResults"]["maximum"] == 10000

    # 3. 双新舰核心字段、枚举与默认值校验
    ads_props = by_name["monitor_google_ads_transparency"]["inputSchema"]["properties"]
    assert {
        "domain",
        "domains",
        "advertiserName",
        "advertiserIds",
        "region",
        "format",
        "daysBack",
        "onlyNewAds",
        "monitorName",
        "includeCreativeDetails",
        "enrichLandingPages",
        "maxResults",
        "maxTotalBytes",
        "proxyConfiguration",
    } <= set(ads_props)
    assert ads_props["format"]["enum"] == ["ALL", "TEXT", "IMAGE", "VIDEO"]
    assert ads_props["onlyNewAds"]["default"] is False
    assert ads_props["enrichLandingPages"]["default"] is False

    rev_props = by_name["monitor_app_store_reviews"]["inputSchema"]["properties"]
    assert {
        "apps",
        "maxReviews",
        "maxReviewsPerApp",
        "sort",
        "minStars",
        "maxStars",
        "country",
        "lang",
        "onlyNewReviews",
        "dedupStoreName",
        "monitorKey",
        "painTagFilter",
        "keyword",
        "includeAppDetails",
    } <= set(rev_props)
    assert rev_props["sort"]["enum"] == ["newest", "relevant", "rating"]
    assert rev_props["onlyNewReviews"]["default"] is False
    assert "crash_bug" in rev_props["painTagFilter"]["enum"]
    assert rev_props["includeAppDetails"]["default"] is True

    # 3b. 第 9 舰 YouTube 频道与评论监控核心字段、枚举、边界与默认值校验
    yt_props = by_name["monitor_youtube_channels_comments"]["inputSchema"]["properties"]
    assert {
        "channels",
        "videoUrls",
        "startUrls",
        "maxVideosPerChannel",
        "includeComments",
        "maxVideosWithComments",
        "maxCommentsPerVideo",
        "commentSort",
        "signalFilter",
        "minUrgencyScore",
        "onlyNewVideos",
        "onlyNewComments",
        "stateKey",
        "stateStoreName",
        "maxTotalBytes",
        "proxyConfiguration",
    } == set(yt_props)
    assert yt_props["commentSort"]["enum"] == ["newest", "top"]
    assert yt_props["commentSort"]["default"] == "newest"
    assert yt_props["signalFilter"]["enum"] == [
        "all",
        "any_signal",
        "buyer_intent",
        "pain_point",
        "feature_request",
        "question",
    ]
    assert yt_props["minUrgencyScore"]["minimum"] == 0 and yt_props["minUrgencyScore"]["maximum"] == 100
    assert yt_props["onlyNewVideos"]["default"] is False
    assert yt_props["onlyNewComments"]["default"] is False
    assert yt_props["stateStoreName"]["default"] == "youtube-monitor-state"

    # 4. 若在主仓库内运行，与真实 Actor 的 input_schema.json 执行逐字段类型/枚举/边界交叉强校验
    actor_schema_pairs = [
        ("search_sec_edgar_funding", REPO_ROOT / "actors" / "sec-edgar-funding-leads" / ".actor" / "input_schema.json"),
        ("search_yc_startups", REPO_ROOT / "actors" / "yc-startup-founder-leads" / ".actor" / "input_schema.json"),
        (
            "monitor_google_ads_transparency",
            REPO_ROOT / "actors" / "google-ads-transparency-scraper" / ".actor" / "input_schema.json",
        ),
        (
            "monitor_app_store_reviews",
            REPO_ROOT / "actors" / "google-play-reviews-scraper" / ".actor" / "input_schema.json",
        ),
        (
            "monitor_youtube_channels_comments",
            REPO_ROOT / "actors" / "youtube-channel-comments-monitor" / ".actor" / "input_schema.json",
        ),
    ]
    for tool_name, schema_path in actor_schema_pairs:
        if not schema_path.exists():
            continue
        actor_props = json.loads(schema_path.read_text(encoding="utf-8"))["properties"]
        mcp_props = by_name[tool_name]["inputSchema"]["properties"]
        # 确保 MCP 暴露的字段集合与 Actor 源 schema 完全对齐（零虚构字段、零遗漏字段）
        assert set(mcp_props) == set(actor_props)
        for key, spec in mcp_props.items():
            src = actor_props[key]
            assert spec["type"] == src["type"], f"{tool_name}.{key} type mismatch"
            if "enum" in src:
                assert spec["enum"] == src["enum"], f"{tool_name}.{key} enum mismatch"
            for bound in ("minimum", "maximum"):
                if bound in src:
                    assert spec[bound] == src[bound], f"{tool_name}.{key} {bound} mismatch"
            if key != "maxResults" and "default" in src:
                assert spec["default"] == src["default"], f"{tool_name}.{key} default mismatch"


def test_nine_prompts_and_two_resources() -> None:
    """验证全部 9 个工作流 Prompt 模板与 2 个 MCP Resources（含 26 个 Public Task 同步校验）。"""
    p_list = server.handle_rpc_request({"jsonrpc": "2.0", "id": 10, "method": "prompts/list"})
    assert p_list is not None
    p_names = {p["name"] for p in p_list["result"]["prompts"]}
    assert len(p_names) == 9
    assert p_names == EXPECTED_PROMPTS

    # 逐一调用全部 8 个 Prompt（含旧 6 个回归 + 新 2 个竞品广告/双端差评模板及分支）
    prompt_cases: list[tuple[str, dict[str, Any], list[str]]] = [
        (
            "competitor-churn-displacement",
            {"competitor_app": "klaviyo-email-marketing"},
            ["extract_app_reviews_and_churn_leads", "shopify-app-churn-leads-with-emails"],
        ),
        (
            "agency-missing-pixel-pitch",
            {"niche": "coffee", "missing_tech": "TikTok Pixel"},
            ["discover_ecommerce_store_leads", "68,100+", "us-shopify-woocommerce-klaviyo-emails"],
        ),
        (
            "fortune500-workday-hiring-radar",
            {"role_keyword": "Machine Learning", "companies": "NVIDIA,Adobe"},
            ["search_workday_jobs", "fortune-500-workday-ai-engineering-jobs"],
        ),
        (
            "multi-ats-ai-hiring-signals",
            {"query": "Snowflake", "days": 7},
            ["search_ats_jobs", "ai-engineering-hiring-signals-multi-ats"],
        ),
        (
            "sec-form-d-funding-radar",
            {"mode": "form_d_leads", "query_or_tickers": "AI", "min_offering_usd": 2000000},
            ["search_sec_edgar_funding", "mode='form_d_leads'", "excludePooledFunds=true", "newly-funded-us-startups-form-d-1m-50m"],
        ),
        (
            "sec-form-d-funding-radar",
            {"mode": "company_filings", "query_or_tickers": "NVDA,AAPL"},
            ["search_sec_edgar_funding", "mode='company_filings'", "NVDA", "sp500-sec-10k-10q-xbrl-financials"],
        ),
        (
            "yc-hiring-startups-outbound",
            {"batches": "W27,F26", "query": "AI", "region": "United States"},
            ["search_yc_startups", "onlyHiring=true", "enrichWebsiteAndContacts=true", "yc-latest-batches-hiring-startups-emails"],
        ),
        (
            "audit_competitor_google_ads",
            {"domains": "shopify.com,nike.com", "region": "US", "enrich_landing_pages": "true"},
            [
                "monitor_google_ads_transparency",
                "onlyNewAds=true",
                "enrichLandingPages=true",
                "google-ads-landing-page-utm-audit",
            ],
        ),
        (
            "audit_competitor_google_ads",
            {"domains": "shopify.com", "region": "DE"},
            [
                "monitor_google_ads_transparency",
                "includeCreativeDetails=true",
                "google-ads-eu-dsa-monitor",
            ],
        ),
        (
            "triage_app_store_churn_reviews",
            {"apps": "com.spotify.music,324684580", "country": "us", "pain_tag": "any"},
            [
                "monitor_app_store_reviews",
                "onlyNewReviews=true",
                "ios-android-dual-store-pain-tracker",
            ],
        ),
        (
            "triage_app_store_churn_reviews",
            {"apps": "com.spotify.music", "country": "us", "pain_tag": "crash_bug"},
            [
                "monitor_app_store_reviews",
                "painTagFilter='crash_bug'",
                "app-version-crash-regression-monitor",
            ],
        ),
        (
            "hunt_youtube_buyer_intent_leads",
            {"channels": "@GoogleDevelopers,@OpenAI", "signal_filter": "buyer_intent", "min_urgency_score": 45},
            [
                "monitor_youtube_channels_comments",
                "commentSort='newest'",
                "signalFilter='buyer_intent'",
                "minUrgencyScore=45",
                "onlyNewComments=true",
                "youtube-buyer-intent-lead-radar",
            ],
        ),
        (
            "hunt_youtube_buyer_intent_leads",
            {"channels": "@GoogleDevelopers", "signal_filter": "pain_point"},
            [
                "monitor_youtube_channels_comments",
                "signalFilter='pain_point'",
                "minUrgencyScore=35",
                "youtube-competitor-pain-monitor",
            ],
        ),
    ]
    for idx, (p_name, p_args, expected_substrings) in enumerate(prompt_cases, start=100):
        resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": idx,
                "method": "prompts/get",
                "params": {"name": p_name, "arguments": p_args},
            }
        )
        assert resp is not None
        text = resp["result"]["messages"][0]["content"]["text"]
        for needle in expected_substrings:
            assert needle in text, f"prompt {p_name} missing {needle!r}"

    # 未知 Prompt 返回标准参数错误
    bad_prompt = server.handle_rpc_request(
        {"jsonrpc": "2.0", "id": 199, "method": "prompts/get", "params": {"name": "nonexistent-prompt"}}
    )
    assert bad_prompt is not None and bad_prompt["error"]["code"] == -32602

    # 校验 2 个资源列表与内容
    res_list = server.handle_rpc_request({"jsonrpc": "2.0", "id": 12, "method": "resources/list"})
    assert res_list is not None
    uris = {r["uri"] for r in res_list["result"]["resources"]}
    assert uris == {"noctua://catalog/overview", "noctua://catalog/public-tasks"}

    overview_read = server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 13,
            "method": "resources/read",
            "params": {"uri": "noctua://catalog/overview"},
        }
    )
    assert overview_read is not None
    overview = json.loads(overview_read["result"]["contents"][0]["text"])
    assert overview["serverVersion"] == "2.3.0"
    assert {t["tool"] for t in overview["tools"]} == EXPECTED_TOOLS
    assert overview["ecosystemLinks"]["openDataIndex"] == "https://kkhomej33-netizen.github.io/noctua-open-index/"
    assert overview["ecosystemLinks"]["openSourceCli"] == "https://github.com/kkhomej33-netizen/noctua-ecom-cli"
    assert overview["ecosystemLinks"]["automationBlueprints"] == "https://github.com/kkhomej33-netizen/noctua-automation-blueprints"
    assert (
        overview["ecosystemLinks"]["youtubeBuyerIntentAlertsAction"]
        == "https://github.com/kkhomej33-netizen/youtube-buyer-intent-alerts"
    )

    tasks_read = server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 14,
            "method": "resources/read",
            "params": {"uri": "noctua://catalog/public-tasks"},
        }
    )
    assert tasks_read is not None
    parsed = json.loads(tasks_read["result"]["contents"][0]["text"])
    assert parsed["totalCount"] == 26
    task_ids = {t["taskId"] for t in parsed["publicTasks"]}
    assert task_ids == EXPECTED_PUBLIC_TASK_IDS

    # 验证静态 JSON 文件与代码内定义完全同步，且每条 recommendedPayload 字段均在工具 Schema 中合法
    disk_tasks = json.loads((ROOT_DIR / "mcp" / "public_tasks.json").read_text(encoding="utf-8"))
    assert disk_tasks == parsed["publicTasks"]
    tool_prop_map = {t["name"]: set(t["inputSchema"]["properties"]) for t in server.TOOLS_SPEC}
    for task in disk_tasks:
        valid_keys = tool_prop_map[task["mcpTool"]]
        assert set(task["recommendedPayload"]) <= valid_keys, f"Task {task['id']} payload has unknown keys"

    # 未知资源返回标准参数错误
    bad_res = server.handle_rpc_request(
        {"jsonrpc": "2.0", "id": 15, "method": "resources/read", "params": {"uri": "noctua://unknown"}}
    )
    assert bad_res is not None and bad_res["error"]["code"] == -32602


def test_missing_token_returns_guidance_for_all_nine_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    """验证缺失 APIFY_TOKEN 调用全部 9 个工具时均返回对应 Actor 与 Public Task 清晰指引。"""
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    monkeypatch.delenv("APIFY_API_TOKEN", raising=False)

    expected_actors = {
        "search_ats_jobs": ("kkhome/unified-ats-jobs", "ai-engineering-hiring-signals-multi-ats"),
        "discover_ecommerce_store_leads": ("kkhome/store-tech-leads", "us-shopify-woocommerce-klaviyo-emails"),
        "extract_app_reviews_and_churn_leads": ("kkhome/shopify-chrome-app-reviews", "shopify-app-churn-leads-with-emails"),
        "search_workday_jobs": ("kkhome/workday-jobs-scraper", "fortune-500-workday-ai-engineering-jobs"),
        "search_sec_edgar_funding": ("kkhome/sec-edgar-funding-leads", "newly-funded-us-startups-form-d-1m-50m"),
        "search_yc_startups": ("kkhome/yc-startup-founder-leads", "yc-latest-batches-hiring-startups-emails"),
        "monitor_google_ads_transparency": (
            "kkhome/google-ads-transparency-scraper",
            "google-ads-transparency-by-domain",
        ),
        "monitor_app_store_reviews": (
            "kkhome/google-play-reviews-scraper",
            "google-play-1-to-3-star-churn-monitor",
        ),
        "monitor_youtube_channels_comments": (
            "kkhome/youtube-channel-comments-monitor",
            "youtube-channel-videos-monitor",
        ),
    }

    for idx, (tool_name, (actor_name, task_slug)) in enumerate(expected_actors.items(), start=200):
        resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": idx,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": {"maxResults": 5}},
            }
        )
        assert resp is not None
        assert resp["result"]["isError"] is True
        payload = json.loads(resp["result"]["content"][0]["text"])
        assert payload["error"] == "MISSING_APIFY_TOKEN"
        assert payload["actor"] == actor_name
        assert task_slug in payload["oneClickPublicTaskUrl"]


def test_new_fleet_tools_route_against_mock_apify_api(monkeypatch: pytest.MonkeyPatch) -> None:
    """使用本地临时 HTTP 桩验证第 5/6 舰与 Workday 工具精准路由并透传完整入参。"""
    captured_calls: list[dict[str, Any]] = []

    class _Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # 覆盖标准库 HTTP POST 回调方法
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            captured_calls.append({"path": self.path, "body": body})
            out = json.dumps([{"ok": True, "echoPath": self.path, "echoBody": body}]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, fmt: str, *args: Any) -> None:
            return

    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("APIFY_TOKEN", "mock_token_six_pack")
        monkeypatch.setenv("APIFY_API_BASE", f"http://127.0.0.1:{port}/v2")

        # 1. 第 5 舰 Form D 融资线索模式
        sec_resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 21,
                "method": "tools/call",
                "params": {
                    "name": "search_sec_edgar_funding",
                    "arguments": {
                        "mode": "form_d_leads",
                        "minOfferingAmount": 1000000,
                        "maxOfferingAmount": 50000000,
                        "excludePooledFunds": True,
                        "enrichCompanyWebsite": True,
                        "maxResults": 10,
                    },
                },
            }
        )
        assert sec_resp is not None and sec_resp["result"]["isError"] is False
        assert "kkhome~sec-edgar-funding-leads/run-sync-get-dataset-items" in captured_calls[-1]["path"]
        assert captured_calls[-1]["body"]["excludePooledFunds"] is True

        # 2. 第 6 舰 YC 创企与 ATS 富化模式
        yc_resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 22,
                "method": "tools/call",
                "params": {
                    "name": "search_yc_startups",
                    "arguments": {
                        "batches": ["F26", "S26", "W26"],
                        "onlyHiring": True,
                        "minTeamSize": 5,
                        "regions": ["United States"],
                        "enrichWebsiteAndContacts": True,
                        "maxResults": 10,
                    },
                },
            }
        )
        assert yc_resp is not None and yc_resp["result"]["isError"] is False
        assert "kkhome~yc-startup-founder-leads/run-sync-get-dataset-items" in captured_calls[-1]["path"]
        assert captured_calls[-1]["body"]["batches"] == ["F26", "S26", "W26"]

        # 3. 第 1/2/3/4 舰全部旧工具路由回归确认（确保旧 6 工具 100% 向后兼容）
        legacy_checks = [
            (23, "search_workday_jobs", {"companies": ["NVIDIA"], "searchQuery": "ML", "maxResults": 5}, "kkhome~workday-jobs-scraper"),
            (26, "search_ats_jobs", {"targets": ["stripe.com"], "searchQuery": "Engineer", "maxResults": 5}, "kkhome~unified-ats-jobs"),
            (27, "discover_ecommerce_store_leads", {"countryFilter": "US", "requiredTech": "Klaviyo", "maxResults": 5}, "kkhome~store-tech-leads"),
            (28, "extract_app_reviews_and_churn_leads", {"targets": ["klaviyo-email-marketing"], "maxResults": 5}, "kkhome~shopify-chrome-app-reviews"),
        ]
        for req_id, tool_name, args_obj, expected_slug in legacy_checks:
            resp = server.handle_rpc_request(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": args_obj},
                }
            )
            assert resp is not None and resp["result"]["isError"] is False
            assert f"{expected_slug}/run-sync-get-dataset-items" in captured_calls[-1]["path"]

        # 4. 新舰 A：Google Ads Transparency 路由与增量参数透传校验
        ads_resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 24,
                "method": "tools/call",
                "params": {
                    "name": "monitor_google_ads_transparency",
                    "arguments": {
                        "domains": ["shopify.com", "nike.com"],
                        "region": "US",
                        "format": "VIDEO",
                        "onlyNewAds": True,
                        "monitorName": "daily-video-watch",
                        "enrichLandingPages": False,
                        "maxResults": 25,
                    },
                },
            }
        )
        assert ads_resp is not None and ads_resp["result"]["isError"] is False
        assert "kkhome~google-ads-transparency-scraper/run-sync-get-dataset-items" in captured_calls[-1]["path"]
        assert captured_calls[-1]["body"]["onlyNewAds"] is True
        assert captured_calls[-1]["body"]["domains"] == ["shopify.com", "nike.com"]

        # 5. 新舰 B：Google Play & Apple App Store 双端评论路由与参数透传校验
        rev_resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 25,
                "method": "tools/call",
                "params": {
                    "name": "monitor_app_store_reviews",
                    "arguments": {
                        "apps": ["com.spotify.music", "324684580"],
                        "minStars": 1,
                        "maxStars": 3,
                        "sort": "newest",
                        "onlyNewReviews": True,
                        "painTagFilter": "crash_bug",
                        "maxReviews": 50,
                    },
                },
            }
        )
        assert rev_resp is not None and rev_resp["result"]["isError"] is False
        assert "kkhome~google-play-reviews-scraper/run-sync-get-dataset-items" in captured_calls[-1]["path"]
        assert captured_calls[-1]["body"]["onlyNewReviews"] is True
        assert captured_calls[-1]["body"]["apps"] == ["com.spotify.music", "324684580"]

        # 6. 第 9 舰：YouTube 频道与最新评论买意雷达路由与增量参数透传校验
        yt_resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 29,
                "method": "tools/call",
                "params": {
                    "name": "monitor_youtube_channels_comments",
                    "arguments": {
                        "channels": ["@GoogleDevelopers", "@OpenAI"],
                        "maxVideosPerChannel": 10,
                        "includeComments": True,
                        "maxVideosWithComments": 3,
                        "maxCommentsPerVideo": 60,
                        "commentSort": "newest",
                        "signalFilter": "buyer_intent",
                        "minUrgencyScore": 45,
                        "onlyNewVideos": True,
                        "onlyNewComments": True,
                        "stateKey": "yt-buyer-radar",
                    },
                },
            }
        )
        assert yt_resp is not None and yt_resp["result"]["isError"] is False
        assert "kkhome~youtube-channel-comments-monitor/run-sync-get-dataset-items" in captured_calls[-1]["path"]
        assert captured_calls[-1]["body"]["onlyNewVideos"] is True
        assert captured_calls[-1]["body"]["onlyNewComments"] is True
        assert captured_calls[-1]["body"]["signalFilter"] == "buyer_intent"
        assert captured_calls[-1]["body"]["minUrgencyScore"] == 45
    finally:
        srv.shutdown()
        srv.server_close()


def test_stdio_ndjson_and_content_length_framing() -> None:
    """子进程端到端验证 stdio 双向通信同时兼容 NDJSON 与 Content-Length 帧协议。"""
    env = dict(os.environ)
    env.pop("APIFY_TOKEN", None)

    # 1. NDJSON 帧验证
    ndjson_in = (
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
        + "\n"
        + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        + "\n"
        + json.dumps({"jsonrpc": "2.0", "id": 3, "method": "prompts/list"})
        + "\n"
    ).encode("utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT_DIR / "server.py")],
        input=ndjson_in,
        capture_output=True,
        env=env,
        timeout=10,
        check=True,
    )
    lines = [json.loads(line) for line in proc.stdout.decode("utf-8").splitlines() if line.strip()]
    assert len(lines) == 3
    assert lines[0]["result"]["serverInfo"]["version"] == "2.3.0"
    assert len(lines[1]["result"]["tools"]) == 9
    assert len(lines[2]["result"]["prompts"]) == 9

    # 2. Content-Length 帧验证
    req_bytes = json.dumps({"jsonrpc": "2.0", "id": 9, "method": "resources/list"}).encode("utf-8")
    framed = f"Content-Length: {len(req_bytes)}\r\n\r\n".encode("ascii") + req_bytes
    proc2 = subprocess.run(
        [sys.executable, str(ROOT_DIR / "server.py")],
        input=framed,
        capture_output=True,
        env=env,
        timeout=10,
        check=True,
    )
    raw_out = proc2.stdout.decode("utf-8")
    assert raw_out.startswith("Content-Length:")
    _, body = raw_out.split("\r\n\r\n", 1)
    parsed = json.loads(body)
    assert len(parsed["result"]["resources"]) == 2


def test_packaging_configs_and_readme_crosslinks() -> None:
    """验证 pyproject.toml、Dockerfile、glama.json、claude_desktop_config.json 与 README 生态互链完整合法。"""
    pyproject = tomllib.loads((ROOT_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "2.3.0"
    assert pyproject["project"]["dependencies"] == []

    dockerfile = (ROOT_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert "USER mcpuser" in dockerfile

    glama = json.loads((ROOT_DIR / "glama.json").read_text(encoding="utf-8"))
    assert "kkhomej33-netizen" in glama["maintainers"]

    claude_cfg = json.loads((ROOT_DIR / "mcp" / "claude_desktop_config.json").read_text(encoding="utf-8"))
    args = claude_cfg["mcpServers"]["noctua-b2b-intelligence"]["args"]
    actors_arg = args[-1]
    for slug in (
        "kkhome/unified-ats-jobs",
        "kkhome/store-tech-leads",
        "kkhome/shopify-chrome-app-reviews",
        "kkhome/workday-jobs-scraper",
        "kkhome/sec-edgar-funding-leads",
        "kkhome/yc-startup-founder-leads",
        "kkhome/google-ads-transparency-scraper",
        "kkhome/google-play-reviews-scraper",
        "kkhome/youtube-channel-comments-monitor",
    ):
        assert slug in actors_arg

    readme = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    for required_url in (
        "https://kkhomej33-netizen.github.io/noctua-open-index/",
        "https://github.com/kkhomej33-netizen/noctua-ecom-cli",
        "https://github.com/kkhomej33-netizen/noctua-automation-blueprints",
        "https://github.com/kkhomej33-netizen/youtube-buyer-intent-alerts",
        "https://apify.com/kkhome/sec-edgar-funding-leads",
        "https://apify.com/kkhome/yc-startup-founder-leads",
        "https://apify.com/kkhome/yc-startup-founder-leads/examples/us-yc-ai-startups-verified-emails-tech",
        "https://apify.com/kkhome/google-ads-transparency-scraper",
        "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-transparency-by-domain",
        "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-competitor-video-ads",
        "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-eu-dsa-monitor",
        "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-landing-page-utm-audit",
        "https://apify.com/kkhome/google-play-reviews-scraper",
        "https://apify.com/kkhome/google-play-reviews-scraper/examples/google-play-1-to-3-star-churn-monitor",
        "https://apify.com/kkhome/google-play-reviews-scraper/examples/apple-app-store-competitor-reviews",
        "https://apify.com/kkhome/google-play-reviews-scraper/examples/ios-android-dual-store-pain-tracker",
        "https://apify.com/kkhome/google-play-reviews-scraper/examples/app-version-crash-regression-monitor",
        "https://apify.com/kkhome/youtube-channel-comments-monitor",
        "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-channel-videos-monitor",
        "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-comments-newest-scraper",
        "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-buyer-intent-lead-radar",
        "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-competitor-pain-monitor",
    ):
        assert required_url in readme
    assert "68,100+" in readme
