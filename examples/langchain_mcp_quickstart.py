#!/usr/bin/env python3
"""Noctua B2B MCP 快速接入 LangChain (`langchain-mcp-adapters`) 实战模板（v2.4.0）。

功能说明：
- 使用 `MultiServerMCPClient` 接入全部 10 个 Noctua Data 官方 MCP Registry 远程 Streamable HTTP 服务端；
- 通过 `--print-config` 支持零外部依赖离线打印并验证配置字典结构（自动脱敏 `${APIFY_TOKEN}`）；
- 在线运行时按需延迟导入 `langchain_mcp_adapters`、`langchain_openai` 与 `langgraph`，挂载全部选中工具给 ReAct Agent。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from typing import Any

# 全部 10 个官方 MCP Registry 远程 Streamable HTTP 服务端地址映射（单一真相源对齐 registry/*/server.json）
REMOTE_MCP_ENDPOINTS: dict[str, str] = {
    "google-ads-transparency-mcp": "https://kkhome--google-ads-transparency-scraper.apify.actor/mcp",
    "app-store-reviews-mcp": "https://kkhome--google-play-reviews-scraper.apify.actor/mcp",
    "youtube-channel-comments-mcp": "https://kkhome--youtube-channel-comments-monitor.apify.actor/mcp",
    "ecommerce-store-leads-mcp": "https://kkhome--store-tech-leads.apify.actor/mcp",
    "marketplace-app-reviews-mcp": "https://kkhome--shopify-chrome-app-reviews.apify.actor/mcp",
    "unified-ats-jobs-mcp": "https://kkhome--unified-ats-jobs.apify.actor/mcp",
    "workday-jobs-mcp": "https://kkhome--workday-jobs-scraper.apify.actor/mcp",
    "sec-edgar-funding-mcp": "https://kkhome--sec-edgar-funding-leads.apify.actor/mcp",
    "yc-startup-leads-mcp": "https://kkhome--yc-startup-founder-leads.apify.actor/mcp",
    "noctua-b2b-intelligence-mcp": (
        "https://mcp.apify.com/?tools=kkhome/store-tech-leads,"
        "kkhome/shopify-chrome-app-reviews,kkhome/unified-ats-jobs,"
        "kkhome/workday-jobs-scraper,kkhome/sec-edgar-funding-leads,"
        "kkhome/yc-startup-founder-leads"
    ),
}

# 常用场景预设组合，方便按业务流快速裁剪工具面
PRESETS: dict[str, list[str]] = {
    "all": list(REMOTE_MCP_ENDPOINTS.keys()),
    "competitive": [
        "google-ads-transparency-mcp",
        "app-store-reviews-mcp",
        "youtube-channel-comments-mcp",
    ],
    "gtm": [
        "ecommerce-store-leads-mcp",
        "sec-edgar-funding-mcp",
        "yc-startup-leads-mcp",
        "unified-ats-jobs-mcp",
    ],
}


def build_langchain_mcp_config(
    server_names: list[str],
    token: str | None = None,
    *,
    masked: bool = False,
) -> dict[str, dict[str, Any]]:
    """构造面向 `langchain_mcp_adapters.client.MultiServerMCPClient` 的标准配置字典。"""
    auth_header = "Bearer ${APIFY_TOKEN}" if masked else f"Bearer {token or ''}"
    config: dict[str, dict[str, Any]] = {}
    for name in server_names:
        if name not in REMOTE_MCP_ENDPOINTS:
            raise KeyError(f"Unknown MCP server name: {name}")
        config[name] = {
            "transport": "streamable_http",
            "url": REMOTE_MCP_ENDPOINTS[name],
            "headers": {
                "Authorization": auth_header,
            },
        }
    return config


async def run_langchain_agent(server_names: list[str], token: str, model_name: str, prompt: str) -> str:
    """加载远程 MCP 工具并启动 LangChain / LangGraph ReAct Agent 执行实时调研。"""
    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient
        from langchain_openai import ChatOpenAI
        from langgraph.prebuilt import create_react_agent
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional LangChain dependencies. Install them with:\n"
            "  pip install langchain-mcp-adapters langchain-openai langgraph\n"
            "Or inspect the config offline with: python3 examples/langchain_mcp_quickstart.py --print-config"
        ) from exc

    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY environment variable is required to run the LangChain agent.")

    mcp_config = build_langchain_mcp_config(server_names, token=token, masked=False)
    client = MultiServerMCPClient(mcp_config)
    tools = await client.get_tools()

    llm = ChatOpenAI(model=model_name, temperature=0)
    agent = create_react_agent(llm, tools)
    result = await agent.ainvoke({"messages": [("user", prompt)]})
    messages = result.get("messages") or []
    if not messages:
        return ""
    last_msg = messages[-1]
    return str(getattr(last_msg, "content", last_msg))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="LangChain MultiServerMCPClient quickstart for Noctua Data's 10 Official MCP Registry servers.",
    )
    parser.add_argument(
        "--print-config",
        action="store_true",
        help="Print the sanitized MultiServerMCPClient configuration JSON offline and exit.",
    )
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS.keys()),
        default="all",
        help="Predefined server group when --servers is not explicitly set (default: all).",
    )
    parser.add_argument(
        "--servers",
        default="",
        help="Optional comma-separated server names overriding --preset.",
    )
    parser.add_argument(
        "--model",
        default="gpt-4.1-mini",
        help="OpenAI chat model name for LangChain agent execution (default: gpt-4.1-mini).",
    )
    parser.add_argument(
        "--prompt",
        default=(
            "Find 5 US Shopify stores using Klaviyo without TikTok Pixel and summarize any recent "
            "Google Ads creatives for shopify.com."
        ),
        help="Prompt sent to the LangChain ReAct agent during live execution.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """主入口函数。"""
    args = parse_args(argv)
    if args.servers.strip():
        selected = [s.strip() for s in args.servers.split(",") if s.strip()]
    else:
        selected = list(PRESETS[args.preset])

    unknown = [s for s in selected if s not in REMOTE_MCP_ENDPOINTS]
    if unknown:
        print(
            f"Error: unknown server(s): {', '.join(unknown)}. Valid servers: {', '.join(REMOTE_MCP_ENDPOINTS)}",
            file=sys.stderr,
        )
        return 2

    if args.print_config:
        cfg = build_langchain_mcp_config(selected, masked=True)
        output = {
            "clientClass": "langchain_mcp_adapters.client.MultiServerMCPClient",
            "transport": "streamable_http",
            "serverCount": len(cfg),
            "servers": cfg,
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0

    token = (os.environ.get("APIFY_TOKEN") or os.environ.get("APIFY_API_TOKEN") or "").strip()
    if not token:
        print(
            "Error: APIFY_TOKEN environment variable is required for live execution.\n"
            "Get a free token ($5/month credit): https://console.apify.com/settings/integrations\n"
            "Or verify the config structure offline: python3 examples/langchain_mcp_quickstart.py --print-config",
            file=sys.stderr,
        )
        return 1

    try:
        answer = asyncio.run(run_langchain_agent(selected, token, args.model, args.prompt))
        print(answer)
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
