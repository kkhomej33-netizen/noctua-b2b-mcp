#!/usr/bin/env python3
"""Noctua B2B MCP 远程 Streamable HTTP 实战演示脚本（v2.4.0）。

提供双模式运行能力（零重外部依赖，仅需 Python 3.10+ 标准库即可离线验通或直连调用）：
1. 原生 Streamable HTTP JSON-RPC 2.0 客户端模式（--mode http）：使用标准库 urllib 通过
   `Authorization: Bearer $APIFY_TOKEN` 直接调用 4 个官方 MCP Registry 远程服务端；
2. OpenAI Agents SDK 模式（--mode openai-agents）：通过 `MCPServerStreamableHttp` 挂载
   远程服务端供 OpenAI Agent 自主编排（仅在启用该模式时延迟导入 `openai-agents`）；
3. 离线验证模式（--offline-demo）：零网络调用，完整校验 4 个端点的请求构造、SDK 参数装配
   与 JSON / SSE 响应解析链路。
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import dataclasses
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from typing import Any

MCP_PROTOCOL_VERSION = "2025-03-26"
CLIENT_NAME = "noctua-openai-agents-starter"
CLIENT_VERSION = "2.4.0"


@dataclasses.dataclass(frozen=True)
class RemoteMcpTarget:
    """远程 Streamable HTTP MCP 端点及其默认演示工具调用契约。"""

    key: str
    registry_id: str
    url: str
    tool_name: str
    default_arguments: dict[str, Any]
    summary: str


# 覆盖 4 个高频 B2B GTM 与竞品监控官方远程 MCP 端点（工具名与参数严格对齐各 Actor 原生 /mcp 契约）
MCP_TARGETS: dict[str, RemoteMcpTarget] = {
    "google-ads-transparency-mcp": RemoteMcpTarget(
        key="google-ads-transparency-mcp",
        registry_id="io.github.kkhomej33-netizen/google-ads-transparency-mcp",
        url="https://kkhome--google-ads-transparency-scraper.apify.actor/mcp",
        tool_name="search_google_ads",
        default_arguments={
            "domain": "shopify.com",
            "region": "US",
            "format": "ALL",
            "onlyNewAds": True,
            "maxResults": 5,
        },
        summary="Audit competitor Google Search, Display, and YouTube ad creatives via Transparency Center.",
    ),
    "ecommerce-store-leads-mcp": RemoteMcpTarget(
        key="ecommerce-store-leads-mcp",
        registry_id="io.github.kkhomej33-netizen/ecommerce-store-leads-mcp",
        url="https://kkhome--store-tech-leads.apify.actor/mcp",
        tool_name="discover_ecommerce_stores",
        default_arguments={
            "countryFilter": "US",
            "requiredTech": "Klaviyo",
            "missingTech": "TikTok Pixel",
            "onlyWithEmail": True,
            "maxResults": 5,
        },
        summary="Discover verified Shopify & WooCommerce stores filtered by installed/missing tech stack and emails.",
    ),
    "sec-edgar-funding-mcp": RemoteMcpTarget(
        key="sec-edgar-funding-mcp",
        registry_id="io.github.kkhomej33-netizen/sec-edgar-funding-mcp",
        url="https://kkhome--sec-edgar-funding-leads.apify.actor/mcp",
        tool_name="search_sec_form_d_leads",
        default_arguments={
            "minOfferingAmount": 1000000,
            "maxOfferingAmount": 50000000,
            "excludePooledFunds": True,
            "enrichCompanyWebsite": True,
            "maxResults": 5,
        },
        summary="Pull newly funded US operating startups from live SEC Form D filings with website/email enrichment.",
    ),
    "yc-startup-leads-mcp": RemoteMcpTarget(
        key="yc-startup-leads-mcp",
        registry_id="io.github.kkhomej33-netizen/yc-startup-leads-mcp",
        url="https://kkhome--yc-startup-founder-leads.apify.actor/mcp",
        tool_name="search_yc_startups",
        default_arguments={
            "batches": ["W27", "F26", "S26"],
            "onlyHiring": True,
            "minTeamSize": 5,
            "enrichWebsiteAndContacts": True,
            "maxResults": 5,
        },
        summary="Query 6,400+ daily-synced Y Combinator startups with public emails, ATS boards, and tech signals.",
    ),
}


def build_auth_headers(token: str, *, masked: bool = False) -> dict[str, str]:
    """构造标准 Streamable HTTP MCP 请求头，支持脱敏模式防止日志泄露令牌。"""
    auth_value = "Bearer ${APIFY_TOKEN}" if masked else f"Bearer {token}"
    return {
        "Authorization": auth_value,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
        "User-Agent": f"{CLIENT_NAME}/{CLIENT_VERSION}",
    }


def build_initialize_request(request_id: int = 1) -> dict[str, Any]:
    """构造标准 MCP `initialize` JSON-RPC 2.0 握手载荷。"""
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "initialize",
        "params": {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {
                "name": CLIENT_NAME,
                "version": CLIENT_VERSION,
            },
        },
    }


def build_tool_call_request(
    tool_name: str,
    arguments: dict[str, Any],
    request_id: int = 2,
) -> dict[str, Any]:
    """构造标准 MCP `tools/call` JSON-RPC 2.0 调用载荷。"""
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments,
        },
    }


def parse_streamable_http_body(raw_body: str, content_type: str = "application/json") -> dict[str, Any]:
    """解析 Streamable HTTP 响应体，同时兼容纯 JSON 与 SSE (`text/event-stream`) 帧。"""
    cleaned = raw_body.strip()
    if not cleaned:
        raise ValueError("Empty response body from MCP server.")

    # 若服务端以 SSE 事件流返回，提取最后一个携带合法 JSON 的 data 帧
    if "text/event-stream" in content_type.lower() or cleaned.startswith(("event:", "data:")):
        last_payload: dict[str, Any] | None = None
        for line in cleaned.splitlines():
            if not line.startswith("data:"):
                continue
            chunk = line[5:].strip()
            if not chunk or chunk == "[DONE]":
                continue
            parsed = json.loads(chunk)
            if isinstance(parsed, dict):
                last_payload = parsed
        if last_payload is None:
            raise ValueError("No valid JSON-RPC data frame found in SSE response.")
        return last_payload

    parsed_json = json.loads(cleaned)
    if not isinstance(parsed_json, dict):
        raise ValueError("Expected JSON object for JSON-RPC 2.0 response.")
    return parsed_json


def parse_mcp_tool_response(rpc_response: dict[str, Any]) -> dict[str, Any]:
    """从标准 MCP `tools/call` JSON-RPC 响应中统一抽取业务数据与错误状态。"""
    if "error" in rpc_response and rpc_response["error"] is not None:
        err = rpc_response["error"]
        return {
            "ok": False,
            "errorCode": err.get("code"),
            "errorMessage": err.get("message", "Unknown JSON-RPC error"),
            "itemsCount": 0,
            "payload": None,
        }

    result = rpc_response.get("result")
    if not isinstance(result, dict):
        raise ValueError("Malformed MCP JSON-RPC response: missing 'result' object.")

    is_error = bool(result.get("isError", False))
    payload: Any = result.get("structuredContent")

    # 若无 structuredContent，则回退解析标准 content[].text 中的 JSON 文本
    if payload is None:
        content_blocks = result.get("content") or []
        for block in content_blocks:
            if isinstance(block, dict) and block.get("type") == "text":
                text_val = str(block.get("text") or "").strip()
                if not text_val:
                    continue
                try:
                    payload = json.loads(text_val)
                except json.JSONDecodeError:
                    payload = {"rawText": text_val}
                break

    items_count = 0
    if isinstance(payload, dict):
        if isinstance(payload.get("items"), list):
            items_count = len(payload["items"])
        elif isinstance(payload.get("count"), int):
            items_count = payload["count"]
    elif isinstance(payload, list):
        items_count = len(payload)

    return {
        "ok": not is_error,
        "isError": is_error,
        "itemsCount": items_count,
        "payload": payload,
    }


def build_openai_agents_server_configs(
    target_keys: list[str],
    token: str,
    *,
    masked: bool = False,
    timeout_seconds: int = 60,
) -> list[dict[str, Any]]:
    """生成可直接传入 OpenAI Agents SDK `MCPServerStreamableHttp` 的服务端参数列表。"""
    configs: list[dict[str, Any]] = []
    headers = {
        "Authorization": "Bearer ${APIFY_TOKEN}" if masked else f"Bearer {token}",
    }
    for key in target_keys:
        target = MCP_TARGETS[key]
        configs.append(
            {
                "name": target.key,
                "registryId": target.registry_id,
                "params": {
                    "url": target.url,
                    "headers": dict(headers),
                    "timeout": timeout_seconds,
                },
            }
        )
    return configs


class StreamableHttpMcpClient:
    """零依赖标准库 Streamable HTTP MCP 客户端，用于直连任意远程 `/mcp` 端点。"""

    def __init__(self, url: str, token: str, *, timeout: int = 60) -> None:
        self.url = url
        self.token = token
        self.timeout = timeout
        self.session_id: str | None = None
        self._ssl_ctx = ssl.create_default_context()

    def send_rpc(self, payload: dict[str, Any]) -> dict[str, Any]:
        """发送单次 JSON-RPC 2.0 HTTP POST 请求并返回解析后的响应字典。"""
        headers = build_auth_headers(self.token, masked=False)
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id

        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout, context=self._ssl_ctx) as resp:
                session_header = resp.headers.get("Mcp-Session-Id")
                if session_header:
                    self.session_id = session_header
                content_type = resp.headers.get("Content-Type", "application/json")
                raw_text = resp.read().decode("utf-8", errors="replace")
                return parse_streamable_http_body(raw_text, content_type)
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} calling {self.url}: {err_body[:400]}") from exc

    def initialize(self) -> dict[str, Any]:
        """执行标准 MCP 握手初始化。"""
        return self.send_rpc(build_initialize_request(request_id=1))

    def call_tool(self, tool_name: str, arguments: dict[str, Any], request_id: int = 2) -> dict[str, Any]:
        """调用目标 MCP 工具并统一解析返回数据。"""
        rpc_resp = self.send_rpc(build_tool_call_request(tool_name, arguments, request_id=request_id))
        return parse_mcp_tool_response(rpc_resp)


def _build_offline_fixture_raw_response(target_key: str) -> tuple[str, str]:
    """构造贴合各 Actor 真实 Output Schema 的离线模拟响应（含 1 条 SSE 帧验证解析兼容性）。"""
    fixtures: dict[str, dict[str, Any]] = {
        "google-ads-transparency-mcp": {
            "count": 1,
            "summary": {"domain": "shopify.com", "region": "US", "newAds": 1},
            "items": [
                {
                    "creativeId": "CR01234567890123456789",
                    "advertiserId": "AR01234567890123456789",
                    "advertiserName": "Shopify Inc.",
                    "advertiserDomain": "shopify.com",
                    "format": "VIDEO",
                    "region": "US",
                    "isNewAd": True,
                    "adTransparencyUrl": "https://adstransparency.google.com/advertiser/AR01234567890123456789/creative/CR01234567890123456789",
                }
            ],
        },
        "ecommerce-store-leads-mcp": {
            "count": 1,
            "items": [
                {
                    "domain": "example-roasters.com",
                    "platform": "shopify",
                    "country": "US",
                    "isShopifyPlus": True,
                    "detectedTech": ["Klaviyo", "Meta Pixel", "Gorgias"],
                    "estimatedMonthlyTechSpendUsd": 350,
                    "emails": ["growth@example-roasters.com"],
                }
            ],
        },
        "sec-edgar-funding-mcp": {
            "count": 1,
            "items": [
                {
                    "companyName": "Acme Robotics Inc.",
                    "cik": "0001999999",
                    "formType": "D",
                    "totalOfferingAmount": 12500000,
                    "industryGroup": "Other Technology",
                    "website": "https://acmerobotics.example",
                    "emails": ["founders@acmerobotics.example"],
                }
            ],
        },
        "yc-startup-leads-mcp": {
            "count": 1,
            "items": [
                {
                    "companyName": "VectorOps AI",
                    "batch": "W27",
                    "status": "Active",
                    "isHiring": True,
                    "teamSize": 12,
                    "website": "https://vectorops.example",
                    "atsProvider": "Ashby",
                    "emails": ["hello@vectorops.example"],
                }
            ],
        },
    }
    payload = fixtures[target_key]
    rpc_envelope = {
        "jsonrpc": "2.0",
        "id": 2,
        "result": {
            "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
            "structuredContent": payload,
            "isError": False,
        },
    }
    # 对最后一个目标使用 SSE 响应帧格式，验证 Streamable HTTP 双格式解析逻辑
    if target_key == "yc-startup-leads-mcp":
        sse_body = f"event: message\ndata: {json.dumps(rpc_envelope, ensure_ascii=False)}\n\n"
        return sse_body, "text/event-stream"
    return json.dumps(rpc_envelope, ensure_ascii=False), "application/json"


def run_offline_demo(target_keys: list[str]) -> dict[str, Any]:
    """执行零网络离线演练：校验全部目标的请求构造、SDK 装配与响应解析。"""
    headers_preview = build_auth_headers("unused", masked=True)
    sdk_configs = build_openai_agents_server_configs(target_keys, "unused", masked=True)
    results: list[dict[str, Any]] = []

    for idx, key in enumerate(target_keys, start=1):
        target = MCP_TARGETS[key]
        init_req = build_initialize_request(request_id=idx * 10 + 1)
        call_req = build_tool_call_request(target.tool_name, target.default_arguments, request_id=idx * 10 + 2)
        raw_body, content_type = _build_offline_fixture_raw_response(key)
        parsed_rpc = parse_streamable_http_body(raw_body, content_type)
        parsed_tool = parse_mcp_tool_response(parsed_rpc)
        results.append(
            {
                "server": target.key,
                "registryId": target.registry_id,
                "url": target.url,
                "toolName": target.tool_name,
                "contentTypeTested": content_type,
                "initializeRequest": init_req,
                "toolCallRequest": call_req,
                "parsedResponse": parsed_tool,
            }
        )

    return {
        "mode": "offline-demo",
        "protocolVersion": MCP_PROTOCOL_VERSION,
        "headersTemplate": headers_preview,
        "openaiAgentsServerConfigs": sdk_configs,
        "verifiedTargetsCount": len(results),
        "targets": results,
    }


def run_http_live(target_keys: list[str], token: str) -> dict[str, Any]:
    """使用标准库 Streamable HTTP 客户端真实调用选定的远程 MCP 服务端。"""
    outputs: list[dict[str, Any]] = []
    for key in target_keys:
        target = MCP_TARGETS[key]
        client = StreamableHttpMcpClient(target.url, token)
        init_resp = client.initialize()
        tool_resp = client.call_tool(target.tool_name, target.default_arguments)
        outputs.append(
            {
                "server": target.key,
                "url": target.url,
                "toolName": target.tool_name,
                "serverInfo": (init_resp.get("result") or {}).get("serverInfo"),
                "response": tool_resp,
            }
        )
    return {
        "mode": "http",
        "verifiedTargetsCount": len(outputs),
        "targets": outputs,
    }


async def run_openai_agents_live(target_keys: list[str], token: str, prompt: str) -> str:
    """使用官方 OpenAI Agents SDK (`MCPServerStreamableHttp`) 编排多端点联合研究。"""
    try:
        from agents import Agent, Runner
        from agents.mcp import MCPServerStreamableHttp
    except ImportError as exc:
        raise RuntimeError(
            "OpenAI Agents SDK is not installed. Run `pip install openai-agents` "
            "or use `--mode http` / `--offline-demo` with zero external dependencies."
        ) from exc

    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY environment variable is required for `--mode openai-agents`.")

    server_configs = build_openai_agents_server_configs(target_keys, token, masked=False)
    async with contextlib.AsyncExitStack() as stack:
        mcp_servers = []
        for cfg in server_configs:
            srv = await stack.enter_async_context(
                MCPServerStreamableHttp(
                    name=cfg["name"],
                    params=cfg["params"],
                    cache_tools_list=True,
                )
            )
            mcp_servers.append(srv)

        agent = Agent(
            name="Noctua B2B GTM Analyst",
            instructions=(
                "You are a concise B2B GTM research analyst. Use the attached Noctua MCP servers "
                "to collect live market signals and return a structured executive summary."
            ),
            mcp_servers=mcp_servers,
        )
        run_result = await Runner.run(agent, prompt)
        return str(run_result.final_output)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="Noctua B2B MCP Starter: Dual-mode OpenAI Agents SDK & Zero-Dep Streamable HTTP JSON-RPC 2.0 client.",
    )
    parser.add_argument(
        "--offline-demo",
        action="store_true",
        help="Validate request building, OpenAI Agents params, and JSON/SSE response parsing offline without API keys.",
    )
    parser.add_argument(
        "--mode",
        choices=["http", "openai-agents"],
        default="http",
        help="Execution mode when not running --offline-demo (default: http).",
    )
    parser.add_argument(
        "--targets",
        default=",".join(MCP_TARGETS.keys()),
        help="Comma-separated remote MCP server keys (default: all 4 core GTM servers).",
    )
    parser.add_argument(
        "--prompt",
        default=(
            "Audit recent Google Ads for shopify.com, list 3 US Shopify stores using Klaviyo without TikTok Pixel, "
            "and highlight 3 actively hiring YC startups from recent batches."
        ),
        help="Natural-language prompt used in --mode openai-agents.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """主入口函数。"""
    args = parse_args(argv)
    target_keys = [k.strip() for k in args.targets.split(",") if k.strip()]
    unknown = [k for k in target_keys if k not in MCP_TARGETS]
    if unknown:
        print(f"Error: unknown target(s): {', '.join(unknown)}. Valid keys: {', '.join(MCP_TARGETS)}", file=sys.stderr)
        return 2
    if not target_keys:
        print("Error: --targets must specify at least one server key.", file=sys.stderr)
        return 2

    if args.offline_demo:
        report = run_offline_demo(target_keys)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    token = (os.environ.get("APIFY_TOKEN") or os.environ.get("APIFY_API_TOKEN") or "").strip()
    if not token:
        print(
            "Error: APIFY_TOKEN environment variable is required for live calls.\n"
            "Get a free token ($5/month credit): https://console.apify.com/settings/integrations\n"
            "Or run offline verification: python3 examples/openai_agents_mcp_demo.py --offline-demo",
            file=sys.stderr,
        )
        return 1

    try:
        if args.mode == "http":
            live_report = run_http_live(target_keys, token)
            print(json.dumps(live_report, ensure_ascii=False, indent=2))
            return 0

        final_text = asyncio.run(run_openai_agents_live(target_keys, token, args.prompt))
        print(final_text)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
