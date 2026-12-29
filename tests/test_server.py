"""Noctua B2B MCP Server v2.0.0 全链路协议与工具测试套件。"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

# 确保可直接导入同目录的 server.py 模块
ROOT_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import server  # noqa: E402


def test_initialize_ping_and_four_tools() -> None:
    """验证 initialize 握手、ping 与全部 4 个 MCP 工具（含新增 search_workday_jobs）。"""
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
    assert init_resp["result"]["serverInfo"]["version"] == "2.0.0"

    ping_resp = server.handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert ping_resp == {"jsonrpc": "2.0", "id": 2, "result": {}}

    # 通知消息无 id，不应返回响应
    assert server.handle_rpc_request({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    tools_resp = server.handle_rpc_request({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    assert tools_resp is not None
    tools = tools_resp["result"]["tools"]
    names = {t["name"] for t in tools}
    assert names == {
        "search_ats_jobs",
        "discover_ecommerce_store_leads",
        "extract_app_reviews_and_churn_leads",
        "search_workday_jobs",
    }
    workday_tool = next(t for t in tools if t["name"] == "search_workday_jobs")
    props = workday_tool["inputSchema"]["properties"]
    assert {"companies", "searchQuery", "postedWithinDays", "minSalary", "skipPreviousJobs"} <= set(props)


def test_four_prompts_and_public_tasks_resource() -> None:
    """验证 4 个工作流 Prompt 模板与 `noctua://catalog/public-tasks` 资源内容一致。"""
    p_list = server.handle_rpc_request({"jsonrpc": "2.0", "id": 10, "method": "prompts/list"})
    assert p_list is not None
    p_names = {p["name"] for p in p_list["result"]["prompts"]}
    assert p_names == {
        "competitor-churn-displacement",
        "agency-missing-pixel-pitch",
        "fortune500-workday-hiring-radar",
        "multi-ats-ai-hiring-signals",
    }

    wd_prompt = server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "prompts/get",
            "params": {
                "name": "fortune500-workday-hiring-radar",
                "arguments": {"role_keyword": "Machine Learning", "companies": "NVIDIA,Adobe"},
            },
        }
    )
    assert wd_prompt is not None
    prompt_text = wd_prompt["result"]["messages"][0]["content"]["text"]
    assert "search_workday_jobs" in prompt_text
    assert "fortune-500-workday-ai-engineering-jobs" in prompt_text

    res_list = server.handle_rpc_request({"jsonrpc": "2.0", "id": 12, "method": "resources/list"})
    assert res_list is not None
    uris = {r["uri"] for r in res_list["result"]["resources"]}
    assert uris == {"noctua://catalog/overview", "noctua://catalog/public-tasks"}

    tasks_read = server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 13,
            "method": "resources/read",
            "params": {"uri": "noctua://catalog/public-tasks"},
        }
    )
    assert tasks_read is not None
    parsed = json.loads(tasks_read["result"]["contents"][0]["text"])
    task_ids = {t["taskId"] for t in parsed["publicTasks"]}
    assert task_ids == {
        "yxkgu8aDOlY6gXaKd",
        "250LYC2dPGH4HBhzM",
        "lcfsQTh9dUzu2XxcJ",
        "sSygyUqBdXLqwc9sr",
    }

    # 验证静态 JSON 文件与代码内定义同步
    disk_tasks = json.loads((ROOT_DIR / "mcp" / "public_tasks.json").read_text(encoding="utf-8"))
    assert {t["taskId"] for t in disk_tasks} == task_ids

    # 未知资源返回标准参数错误
    bad_res = server.handle_rpc_request(
        {"jsonrpc": "2.0", "id": 14, "method": "resources/read", "params": {"uri": "noctua://unknown"}}
    )
    assert bad_res is not None and bad_res["error"]["code"] == -32602


def test_missing_token_returns_public_task_guidance(monkeypatch: pytest.MonkeyPatch) -> None:
    """验证缺失 APIFY_TOKEN 调用 search_workday_jobs 时返回带 Public Task 链接的清晰指引。"""
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    monkeypatch.delenv("APIFY_API_TOKEN", raising=False)

    resp = server.handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 20,
            "method": "tools/call",
            "params": {"name": "search_workday_jobs", "arguments": {"companies": ["NVIDIA"], "maxResults": 5}},
        }
    )
    assert resp is not None
    assert resp["result"]["isError"] is True
    payload = json.loads(resp["result"]["content"][0]["text"])
    assert payload["error"] == "MISSING_APIFY_TOKEN"
    assert payload["actor"] == "kkhome/workday-jobs-scraper"
    assert "fortune-500-workday-ai-engineering-jobs" in payload["oneClickPublicTaskUrl"]


def test_workday_tool_call_against_mock_apify_api(monkeypatch: pytest.MonkeyPatch) -> None:
    """使用本地临时 HTTP 桩验证 search_workday_jobs 精准路由至 kkhome~workday-jobs-scraper。"""
    captured: dict[str, Any] = {}

    class _Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            captured["path"] = self.path
            captured["body"] = json.loads(self.rfile.read(n).decode("utf-8"))
            out = json.dumps(
                [{"company": "NVIDIA", "title": "Senior ML Engineer", "salaryMin": 200000, "salaryMax": 310000}]
            ).encode("utf-8")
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
        monkeypatch.setenv("APIFY_TOKEN", "mock_token_wd")
        monkeypatch.setenv("APIFY_API_BASE", f"http://127.0.0.1:{port}/v2")
        resp = server.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 21,
                "method": "tools/call",
                "params": {
                    "name": "search_workday_jobs",
                    "arguments": {"companies": ["NVIDIA"], "searchQuery": "ML", "maxResults": 5},
                },
            }
        )
        assert resp is not None
        assert resp["result"]["isError"] is False
        items = json.loads(resp["result"]["content"][0]["text"])
        assert items[0]["company"] == "NVIDIA"
        assert "kkhome~workday-jobs-scraper/run-sync-get-dataset-items" in captured["path"]
        assert captured["body"]["companies"] == ["NVIDIA"]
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
    assert len(lines) == 2
    assert lines[0]["result"]["serverInfo"]["version"] == "2.0.0"
    assert len(lines[1]["result"]["tools"]) == 4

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


def test_glama_and_claude_config_json_valid() -> None:
    """验证 glama.json 与 claude_desktop_config.json 结构合法且包含全部 4 个 Actor。"""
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
    ):
        assert slug in actors_arg
