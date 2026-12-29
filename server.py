#!/usr/bin/env python3
"""Noctua Data 官方轻量 MCP Server 网关 (v2.0.0)：零外部依赖实现标准 MCP JSON-RPC 2.0 协议，
桥接 NOCTUA 四大 Apify 云端 B2B 数据引擎与 4 个公开预配置 Public Task 模板。
"""

from __future__ import annotations

import json
import os
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

SERVER_NAME = "noctua-b2b-mcp"
SERVER_VERSION = "2.0.0"
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05", "2024-10-07")

# MCP 工具名称到 Apify 云端 Actor Slug 的映射表
ACTOR_ENDPOINTS: dict[str, str] = {
    "search_ats_jobs": "kkhome~unified-ats-jobs",
    "discover_ecommerce_store_leads": "kkhome~store-tech-leads",
    "extract_app_reviews_and_churn_leads": "kkhome~shopify-chrome-app-reviews",
    "search_workday_jobs": "kkhome~workday-jobs-scraper",
}

# 4 个已上线公开预配置 Apify Public Task 模板元数据（与 Apify Store 落地页一致）
PUBLIC_TASKS_SPEC: list[dict[str, Any]] = [
    {
        "id": "us-shopify-woocommerce-klaviyo-emails",
        "title": "US Shopify & WooCommerce Leads (Klaviyo + Verified Emails)",
        "mcpTool": "discover_ecommerce_store_leads",
        "actor": "kkhome/store-tech-leads",
        "taskId": "yxkgu8aDOlY6gXaKd",
        "storeUrl": "https://apify.com/kkhome/store-tech-leads",
        "taskUrl": "https://apify.com/kkhome/store-tech-leads/examples/us-shopify-woocommerce-klaviyo-emails",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/yxkgu8aDOlY6gXaKd/run-sync-get-dataset-items",
        "pricingUsdPer1K": 2.00,
        "recommendedPayload": {
            "domains": [],
            "searchQuery": "coffee",
            "platformFilter": "any",
            "countryFilter": "US",
            "requiredTech": "Klaviyo",
            "onlyWithEmail": True,
            "maxResults": 25,
        },
    },
    {
        "id": "fortune-500-workday-ai-engineering-jobs",
        "title": "Fortune 500 Workday AI & Engineering Jobs",
        "mcpTool": "search_workday_jobs",
        "actor": "kkhome/workday-jobs-scraper",
        "taskId": "250LYC2dPGH4HBhzM",
        "storeUrl": "https://apify.com/kkhome/workday-jobs-scraper",
        "taskUrl": "https://apify.com/kkhome/workday-jobs-scraper/examples/fortune-500-workday-ai-engineering-jobs",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/250LYC2dPGH4HBhzM/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.00,
        "recommendedPayload": {
            "companies": ["NVIDIA", "salesforce.com", "Adobe"],
            "searchQuery": "Machine Learning",
            "postedWithinDays": 14,
            "includeFullDescription": True,
            "maxResultsPerCompany": 15,
            "maxResults": 30,
        },
    },
    {
        "id": "shopify-app-churn-leads-with-emails",
        "title": "Shopify App Churn Leads With Verified Merchant Emails",
        "mcpTool": "extract_app_reviews_and_churn_leads",
        "actor": "kkhome/shopify-chrome-app-reviews",
        "taskId": "lcfsQTh9dUzu2XxcJ",
        "storeUrl": "https://apify.com/kkhome/shopify-chrome-app-reviews",
        "taskUrl": "https://apify.com/kkhome/shopify-chrome-app-reviews/examples/shopify-app-churn-leads-with-emails",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/lcfsQTh9dUzu2XxcJ/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.00,
        "recommendedPayload": {
            "targets": ["https://apps.shopify.com/klaviyo-email-marketing"],
            "platformFilter": "shopify",
            "outputMode": "reviews_and_leads",
            "minRating": 1,
            "maxRating": 2,
            "onlyChurnSignals": True,
            "enrichMerchantLeads": True,
            "onlyWithMerchantEmail": True,
            "maxResults": 25,
        },
    },
    {
        "id": "ai-engineering-hiring-signals-multi-ats",
        "title": "AI & Engineering Hiring Signals Across 7 ATS Platforms",
        "mcpTool": "search_ats_jobs",
        "actor": "kkhome/unified-ats-jobs",
        "taskId": "sSygyUqBdXLqwc9sr",
        "storeUrl": "https://apify.com/kkhome/unified-ats-jobs",
        "taskUrl": "https://apify.com/kkhome/unified-ats-jobs/examples/ai-engineering-hiring-signals-multi-ats",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/sSygyUqBdXLqwc9sr/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "targets": ["airtable.com", "mistral.ai", "https://jobs.ashbyhq.com/openai"],
            "searchQuery": "Engineer",
            "postedWithinDays": 14,
            "includeDescription": True,
            "maxResults": 25,
        },
    },
]

_TOOL_TO_TASK: dict[str, dict[str, Any]] = {item["mcpTool"]: item for item in PUBLIC_TASKS_SPEC}

# 暴露给 MCP 客户端与自省扫描器的四大工具及完整安全注解
TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "search_ats_jobs",
        "description": (
            "Query 780,000+ live verified job postings across 4,066+ employers on 7 ATS platforms "
            "(Workday, Greenhouse, Ashby, Lever, SmartRecruiters, Recruitee, Workable) or resolve "
            "bare company domains (e.g. 'airtable.com', 'mistral.ai') into active roles, normalized "
            "salaries, and 90+ B2B technographic buying signals ($1.50/1K)."
        ),
        "annotations": {
            "title": "Search Live ATS Jobs & B2B Tech Signals",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "targets": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of bare company domains (e.g. 'mistral.ai'), career URLs, or ATS board URLs. Leave empty to search across the built-in 4,066-company index.",
                },
                "searchQuery": {
                    "type": "string",
                    "description": "Job title, skill, or tool keyword filter (e.g. 'AI Engineer', 'RevOps', 'Snowflake').",
                },
                "searchInDescription": {
                    "type": "boolean",
                    "description": "Also match searchQuery anywhere inside the full job description body.",
                    "default": False,
                },
                "locationQuery": {
                    "type": "string",
                    "description": "Country, state, or city filter (e.g. 'United States', 'Remote', 'London').",
                },
                "remoteOnly": {
                    "type": "boolean",
                    "description": "Return only remote-eligible positions.",
                    "default": False,
                },
                "postedWithinDays": {
                    "type": "integer",
                    "description": "Incremental recency filter in days (e.g. 7 or 30). 0 means all active roles.",
                    "default": 0,
                },
                "minSalaryUsd": {
                    "type": "integer",
                    "description": "Minimum annualized disclosed salary in USD (0 = any).",
                    "default": 0,
                },
                "maxResultsPerCompany": {
                    "type": "integer",
                    "description": "Cap matching jobs per single employer board.",
                    "default": 50,
                },
                "includeDescription": {
                    "type": "boolean",
                    "description": "Include clean plain-text job description.",
                    "default": True,
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Maximum number of job records to return (1-500).",
                    "default": 20,
                },
            },
        },
    },
    {
        "name": "discover_ecommerce_store_leads",
        "description": (
            "Discover verified B2B ecommerce leads across 16,345+ indexed storefronts "
            "(10,148 Shopify + 6,197 custom-domain WooCommerce) plus live web niche search, "
            "or enrich a list of domains with contact emails (incl. Cloudflare decryption), phones, "
            "postal addresses, 65+ installed apps, Shopify OS 2.0 Web Pixels, Shopify Plus status, "
            "and estimated monthly SaaS tech spend ($2.00/1K)."
        ),
        "annotations": {
            "title": "Discover & Enrich Shopify / WooCommerce Store Leads",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of store domains to enrich directly. Leave empty to discover stores by niche/tech criteria.",
                },
                "searchQuery": {
                    "type": "string",
                    "description": "Niche or product keyword (e.g. 'coffee', 'skincare', 'pickleball').",
                },
                "platformFilter": {
                    "type": "string",
                    "enum": ["any", "shopify", "woocommerce"],
                    "description": "Filter by ecommerce platform.",
                    "default": "any",
                },
                "countryFilter": {
                    "type": "string",
                    "description": "Two-letter ISO country code (e.g. 'US', 'GB', 'AU', 'CA', 'DE').",
                },
                "requiredTech": {
                    "type": "string",
                    "description": "App or pixel that must be installed (e.g. 'Klaviyo', 'Meta Pixel').",
                },
                "missingTech": {
                    "type": "string",
                    "description": "App or pixel that must NOT be installed (ideal for agency pitch lists, e.g. 'TikTok Pixel').",
                },
                "requiredSocial": {
                    "type": "string",
                    "enum": ["none", "any", "instagram", "tiktok", "facebook", "youtube", "linkedin", "pinterest", "twitter"],
                    "description": "Optional required active social media profile.",
                    "default": "none",
                },
                "onlyShopifyPlus": {
                    "type": "boolean",
                    "description": "Return only verified Shopify Plus storefronts.",
                    "default": False,
                },
                "minTechSpendUsd": {
                    "type": "integer",
                    "description": "Minimum estimated monthly software spend in USD (e.g. 100).",
                    "default": 0,
                },
                "onlyWithEmail": {
                    "type": "boolean",
                    "description": "Return only stores with at least one verified contact email.",
                    "default": True,
                },
                "skipPreviousStores": {
                    "type": "boolean",
                    "description": "Enable cross-run deduplication so previously delivered domains are never billed twice.",
                    "default": False,
                },
                "dedupListName": {
                    "type": "string",
                    "description": "Campaign deduplication bucket name when skipPreviousStores is true.",
                    "default": "default",
                },
                "excludeDomains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional CRM/client domains to exclude from results.",
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Maximum number of store leads to return (1-200).",
                    "default": 15,
                },
            },
        },
    },
    {
        "name": "extract_app_reviews_and_churn_leads",
        "description": (
            "Extract reviews, category/partner benchmarks, pricing tiers, Built for Shopify badges, "
            "Chrome manifest permissions, and deterministic B2B pain/churn signals from Shopify App Store, "
            "Chrome Web Store, and WordPress.org Plugins — and resolve unhappy Shopify app reviewers "
            "into live merchant store domains and verified contact emails ($1.00/1K)."
        ),
        "annotations": {
            "title": "Extract App Reviews, Category Benchmarks & Churn Leads",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "targets": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "App/Extension URLs, handles, 32-char Chrome IDs, or whole Shopify Category / Partner URLs.",
                },
                "searchQuery": {
                    "type": "string",
                    "description": "Keyword to auto-discover apps when targets is empty (e.g. 'email marketing', 'loyalty').",
                },
                "platformFilter": {
                    "type": "string",
                    "enum": ["all", "shopify", "chrome", "wordpress"],
                    "default": "all",
                },
                "outputMode": {
                    "type": "string",
                    "enum": ["reviews_and_leads", "app_profiles_only"],
                    "description": "Choose 'reviews_and_leads' for review pain/churn analysis or 'app_profiles_only' for category benchmarking.",
                    "default": "reviews_and_leads",
                },
                "onlyBuiltForShopify": {
                    "type": "boolean",
                    "description": "Include only apps holding the official 'Built for Shopify' badge.",
                    "default": False,
                },
                "minRating": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5,
                    "default": 1,
                },
                "maxRating": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 5,
                    "default": 2,
                },
                "sortBy": {
                    "type": "string",
                    "enum": ["newest", "lowest_rating", "helpful"],
                    "default": "newest",
                },
                "reviewLanguage": {
                    "type": "string",
                    "enum": ["all", "en", "de", "es", "fr", "pt", "it", "nl", "ja", "zh"],
                    "default": "all",
                },
                "onlyChurnSignals": {
                    "type": "boolean",
                    "description": "Keep only reviews expressing active churn, switching, or severe product/billing pain.",
                    "default": False,
                },
                "painCategoryFilter": {
                    "type": "string",
                    "enum": [
                        "any",
                        "pricing_hike",
                        "billing_trap",
                        "bugs_crashes",
                        "poor_support",
                        "performance_slow",
                        "missing_features",
                        "integration_sync",
                        "ux_confusing",
                    ],
                    "default": "any",
                },
                "postedWithinDays": {
                    "type": "integer",
                    "description": "Fetch only reviews published within the last N days (0 = all time).",
                    "default": 0,
                },
                "enrichMerchantLeads": {
                    "type": "boolean",
                    "description": "Resolve Shopify reviewer store names into live domains and verified emails.",
                    "default": True,
                },
                "onlyWithMerchantEmail": {
                    "type": "boolean",
                    "description": "Deliver only Shopify review leads with a verified merchant contact email.",
                    "default": False,
                },
                "skipPreviousReviews": {
                    "type": "boolean",
                    "description": "Enable cross-run deduplication for recurring competitor monitoring.",
                    "default": False,
                },
                "dedupListName": {
                    "type": "string",
                    "description": "Campaign deduplication bucket name.",
                    "default": "default",
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Maximum items to return (1-200).",
                    "default": 20,
                },
            },
        },
    },
    {
        "name": "search_workday_jobs",
        "description": (
            "Scrape live Workday career portals (myworkdayjobs.com) via pure Workday CXS JSON APIs "
            "by company name (e.g. 'NVIDIA', 'Salesforce', 'Adobe', 'PwC'), bare domain ('nvidia.com'), "
            "or direct Workday URL — OR leave companies empty to search across 1,534+ pre-verified "
            "Fortune 500 & tech Workday portals (560,000+ active jobs) with normalized salaries, "
            "60+ B2B tech stack signals, and cross-run deduplication ($1.00/1K)."
        ),
        "annotations": {
            "title": "Search Workday Enterprise Jobs, Salaries & Tech Signals",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "companies": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Optional list of company names ('NVIDIA', 'Adobe', 'PwC'), bare domains "
                        "('salesforce.com'), or full myworkdayjobs.com URLs. Leave empty to search across "
                        "all 1,534+ pre-verified Fortune 500 Workday portals."
                    ),
                },
                "searchQuery": {
                    "type": "string",
                    "description": "Server-side Workday CXS search keyword (e.g. 'Machine Learning', 'Account Executive', 'Supply Chain').",
                },
                "locationQuery": {
                    "type": "string",
                    "description": "Location substring filter (e.g. 'United States', 'California', 'London', 'Germany').",
                },
                "remoteOnly": {
                    "type": "boolean",
                    "description": "Return only jobs explicitly labeled Remote or distributed.",
                    "default": False,
                },
                "postedWithinDays": {
                    "type": "integer",
                    "description": "Incremental date filter in days (e.g. 1, 7, 30). 0 means all active roles.",
                    "default": 0,
                },
                "minSalary": {
                    "type": "integer",
                    "description": "Minimum annualized salary threshold (e.g. 120000). Hourly bands are annualized automatically.",
                    "default": 0,
                },
                "includeFullDescription": {
                    "type": "boolean",
                    "description": "Fetch full plain-text job description, normalized salaries, and 60+ B2B tech signals.",
                    "default": True,
                },
                "skipPreviousJobs": {
                    "type": "boolean",
                    "description": "Persist delivered Workday job IDs so recurring schedules never bill the same job twice.",
                    "default": False,
                },
                "dedupListName": {
                    "type": "string",
                    "description": "Campaign deduplication bucket name when skipPreviousJobs is enabled.",
                    "default": "default",
                },
                "maxResultsPerCompany": {
                    "type": "integer",
                    "description": "Maximum matching jobs per individual Workday portal.",
                    "default": 25,
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Hard cap on total Workday jobs returned (1-500).",
                    "default": 25,
                },
            },
        },
    },
]

# 内置四大高价值 GTM 工作流提示词模板（精准对应 4 个公开 Public Task 场景）
PROMPTS_SPEC: list[dict[str, Any]] = [
    {
        "name": "competitor-churn-displacement",
        "description": "Find unhappy merchants leaving 1-2 star reviews on a competitor Shopify app and resolve their live store domains and emails.",
        "arguments": [
            {
                "name": "competitor_app",
                "description": "Shopify App handle or URL (e.g. 'klaviyo-email-marketing' or 'yotpo-social-reviews')",
                "required": True,
            }
        ],
    },
    {
        "name": "agency-missing-pixel-pitch",
        "description": "Build a targeted list of high-spend ecommerce stores in a niche that use Klaviyo but lack a specific ad pixel.",
        "arguments": [
            {"name": "niche", "description": "Store niche keyword (e.g. 'skincare', 'coffee')", "required": True},
            {"name": "missing_tech", "description": "Missing pixel or app (e.g. 'TikTok Pixel')", "required": False},
        ],
    },
    {
        "name": "fortune500-workday-hiring-radar",
        "description": "Track fresh AI, engineering, or GTM roles across 1,534+ Fortune 500 Workday portals with disclosed salaries and tech stack signals.",
        "arguments": [
            {"name": "role_keyword", "description": "Target role or skill (e.g. 'Machine Learning', 'RevOps')", "required": True},
            {"name": "companies", "description": "Optional comma-separated company names/domains (e.g. 'NVIDIA,Salesforce,Adobe')", "required": False},
        ],
    },
    {
        "name": "multi-ats-ai-hiring-signals",
        "description": "Scan 4,066+ verified employers across 7 ATS platforms for fresh hiring velocity and B2B software buying intent.",
        "arguments": [
            {"name": "query", "description": "Role or B2B software signal (e.g. 'AI Engineer', 'Snowflake', 'HubSpot')", "required": True},
            {"name": "days", "description": "Lookback window in days (default: 7)", "required": False},
        ],
    },
]

# 暴露给 MCP 客户端的自省资源目录（含完整 4 工具概览与 4 个 Public Task 预设模板）
RESOURCES_SPEC: list[dict[str, Any]] = [
    {
        "uri": "noctua://catalog/overview",
        "name": "Noctua Data B2B Actor Suite Overview (v2)",
        "description": "Capabilities, built-in index coverage, pricing tiers, and Public Task links for all 4 Noctua Data MCP tools.",
        "mimeType": "application/json",
    },
    {
        "uri": "noctua://catalog/public-tasks",
        "name": "Noctua Data 4 Pre-Configured Public Task Templates",
        "description": "Ready-to-run Apify Public Task IDs, Store landing URLs, sync API endpoints, and recommended JSON payloads for all 4 Noctua engines.",
        "mimeType": "application/json",
    },
]


def _build_overview_catalog() -> dict[str, Any]:
    """构造 `noctua://catalog/overview` 资源的结构化 JSON 概览。"""
    return {
        "provider": "Noctua Data",
        "serverVersion": SERVER_VERSION,
        "profileUrl": "https://apify.com/kkhome",
        "repositoryUrl": "https://github.com/kkhomej33-netizen/noctua-b2b-mcp",
        "tools": [
            {
                "tool": "search_ats_jobs",
                "actor": "kkhome/unified-ats-jobs",
                "coverage": "4,066+ verified employers, 780K+ active jobs across 7 ATS platforms",
                "pricingUsdPer1K": 1.50,
                "publicTaskUrl": _TOOL_TO_TASK["search_ats_jobs"]["taskUrl"],
            },
            {
                "tool": "discover_ecommerce_store_leads",
                "actor": "kkhome/store-tech-leads",
                "coverage": "16,345+ verified Shopify & WooCommerce stores + live web long-tail discovery",
                "pricingUsdPer1K": 2.00,
                "publicTaskUrl": _TOOL_TO_TASK["discover_ecommerce_store_leads"]["taskUrl"],
            },
            {
                "tool": "extract_app_reviews_and_churn_leads",
                "actor": "kkhome/shopify-chrome-app-reviews",
                "coverage": "Shopify App Store, Chrome Web Store & WordPress Plugins + live merchant domain/email resolution",
                "pricingUsdPer1K": 1.00,
                "publicTaskUrl": _TOOL_TO_TASK["extract_app_reviews_and_churn_leads"]["taskUrl"],
            },
            {
                "tool": "search_workday_jobs",
                "actor": "kkhome/workday-jobs-scraper",
                "coverage": "1,534+ verified Fortune 500 & tech Workday portals (560K+ active jobs) via pure CXS JSON API",
                "pricingUsdPer1K": 1.00,
                "publicTaskUrl": _TOOL_TO_TASK["search_workday_jobs"]["taskUrl"],
            },
        ],
    }


def _call_apify_actor(
    tool_name: str,
    actor_slug: str,
    payload: dict[str, Any],
    *,
    api_base: str | None = None,
) -> tuple[bool, str]:
    """调用 Apify 云端同步数据集接口并返回 JSON 文本；缺 Token 时返回带 Public Task 链接的清晰指引。"""
    token = (os.environ.get("APIFY_TOKEN") or os.environ.get("APIFY_API_TOKEN") or "").strip()
    task_meta = _TOOL_TO_TASK.get(tool_name, {})
    if not token:
        msg = {
            "error": "MISSING_APIFY_TOKEN",
            "message": (
                "Set the APIFY_TOKEN environment variable in your MCP client config to execute live queries. "
                "Apify Free tier includes $5/month free credit at https://console.apify.com/settings/integrations."
            ),
            "actor": actor_slug.replace("~", "/"),
            "storeUrl": task_meta.get("storeUrl", "https://apify.com/kkhome"),
            "oneClickPublicTaskUrl": task_meta.get("taskUrl", "https://apify.com/kkhome"),
        }
        return True, json.dumps(msg, indent=2)

    base = (api_base or os.environ.get("APIFY_API_BASE") or "https://api.apify.com/v2").rstrip("/")
    qs = urllib.parse.urlencode({"token": token, "memory": 256, "timeout": 120})
    url = f"{base}/acts/{actor_slug}/run-sync-get-dataset-items?{qs}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"{SERVER_NAME}/{SERVER_VERSION}",
        },
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=130, context=ctx) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return False, body
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:1000]
        return True, json.dumps({"error": f"HTTP_{exc.code}", "details": err_body}, indent=2)
    except Exception as exc:
        return True, json.dumps({"error": "REQUEST_FAILED", "details": str(exc)}, indent=2)


def handle_rpc_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    """处理单条 MCP JSON-RPC 2.0 请求消息（通知类无 id 消息返回 None）。"""
    method = msg.get("method", "")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    # 协议规定通知消息（无 id）不得回复响应
    if req_id is None:
        return None

    if method == "initialize":
        client_proto = str(params.get("protocolVersion") or "2024-11-05")
        negotiated = client_proto if client_proto in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[0]
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "prompts": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION,
                },
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SPEC}}

    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": PROMPTS_SPEC}}

    if method == "prompts/get":
        p_name = params.get("name")
        p_args = params.get("arguments") or {}
        if p_name == "competitor-churn-displacement":
            comp = p_args.get("competitor_app", "klaviyo-email-marketing")
            task_url = _TOOL_TO_TASK["extract_app_reviews_and_churn_leads"]["taskUrl"]
            text = (
                f"Use extract_app_reviews_and_churn_leads on target '{comp}' with minRating=1, maxRating=2, "
                f"onlyChurnSignals=true, enrichMerchantLeads=true, and summarize top pain points alongside "
                f"verified merchant domains and emails. Reference Public Task template: {task_url}"
            )
        elif p_name == "agency-missing-pixel-pitch":
            niche = p_args.get("niche", "skincare")
            missing = p_args.get("missing_tech", "TikTok Pixel")
            task_url = _TOOL_TO_TASK["discover_ecommerce_store_leads"]["taskUrl"]
            text = (
                f"Use discover_ecommerce_store_leads with searchQuery='{niche}', requiredTech='Klaviyo', "
                f"missingTech='{missing}', minTechSpendUsd=80, onlyWithEmail=true, and skipPreviousStores=true. "
                f"Reference Public Task template: {task_url}"
            )
        elif p_name == "fortune500-workday-hiring-radar":
            role_kw = p_args.get("role_keyword", "Machine Learning")
            raw_cos = str(p_args.get("companies") or "").strip()
            cos_clause = (
                f"companies={[c.strip() for c in raw_cos.split(',') if c.strip()]}"
                if raw_cos
                else "companies=[] (scan across all 1,534+ indexed Fortune 500 Workday portals)"
            )
            task_url = _TOOL_TO_TASK["search_workday_jobs"]["taskUrl"]
            text = (
                f"Use search_workday_jobs with {cos_clause}, searchQuery='{role_kw}', postedWithinDays=14, "
                f"includeFullDescription=true, and summarize disclosed salary ranges and B2B tech stack signals. "
                f"Reference Public Task template: {task_url}"
            )
        elif p_name == "multi-ats-ai-hiring-signals":
            query = p_args.get("query", "AI Engineer")
            days = p_args.get("days", 7)
            task_url = _TOOL_TO_TASK["search_ats_jobs"]["taskUrl"]
            text = (
                f"Use search_ats_jobs with searchQuery='{query}', postedWithinDays={days}, maxResults=25, "
                f"and group hiring employers by companyDomain, disclosed salary range, and detected B2B tech tools. "
                f"Reference Public Task template: {task_url}"
            )
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown prompt: {p_name}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "description": f"Generated workflow prompt for {p_name}",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            },
        }

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES_SPEC}}

    if method == "resources/read":
        uri = str(params.get("uri") or "noctua://catalog/overview")
        if uri == "noctua://catalog/overview":
            payload_obj: Any = _build_overview_catalog()
        elif uri == "noctua://catalog/public-tasks":
            payload_obj = {
                "provider": "Noctua Data",
                "serverVersion": SERVER_VERSION,
                "publicTasks": PUBLIC_TASKS_SPEC,
            }
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps(payload_obj, indent=2),
                    }
                ]
            },
        }

    if method == "tools/call":
        t_name = str(params.get("name") or "")
        t_args = params.get("arguments") or {}
        actor_slug = ACTOR_ENDPOINTS.get(t_name)
        if not actor_slug:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown tool: {t_name}"},
            }
        is_err, out_text = _call_apify_actor(
            t_name,
            actor_slug,
            t_args if isinstance(t_args, dict) else {},
        )
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": out_text}],
                "isError": is_err,
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    """主事件循环：自动兼容标准逐行 JSON (NDJSON) 与 Content-Length 帧格式。"""
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        line = stdin.readline()
        if not line:
            break
        stripped = line.strip()
        if not stripped:
            continue

        use_content_length = False
        if stripped.lower().startswith(b"content-length:"):
            use_content_length = True
            try:
                length = int(stripped.split(b":", 1)[1].strip())
            except ValueError:
                continue
            # 消费 MIME 头部结束空行
            while True:
                hdr = stdin.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            raw_payload = stdin.read(length)
        else:
            raw_payload = stripped

        try:
            req_obj = json.loads(raw_payload.decode("utf-8"))
        except Exception:
            parse_err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error: invalid JSON payload"},
            }
            encoded_err = json.dumps(parse_err, separators=(",", ":")).encode("utf-8")
            if use_content_length:
                stdout.write(f"Content-Length: {len(encoded_err)}\r\n\r\n".encode("ascii") + encoded_err)
            else:
                stdout.write(encoded_err + b"\n")
            stdout.flush()
            continue

        resp_obj = handle_rpc_request(req_obj)
        if resp_obj is not None:
            encoded = json.dumps(resp_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            if use_content_length:
                header = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii")
                stdout.write(header + encoded)
            else:
                stdout.write(encoded + b"\n")
            stdout.flush()


if __name__ == "__main__":
    main()
