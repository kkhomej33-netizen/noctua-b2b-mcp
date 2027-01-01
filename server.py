#!/usr/bin/env python3
"""Noctua Data 官方轻量 MCP Server 网关 (v2.4.0)：零外部依赖实现标准 MCP JSON-RPC 2.0 协议，
桥接 NOCTUA 九大 Apify 云端 B2B 与竞品监控引擎（含 Google Ads 透明度、双端应用商店评论与 YouTube 频道/评论买意雷达）与 26 个公开预配置 Public Task 模板。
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
SERVER_VERSION = "2.4.0"
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05", "2024-10-07")

# 免费开源生态与实时基准站点链接
ECOSYSTEM_LINKS: dict[str, str] = {
    "apifyProfile": "https://apify.com/kkhome",
    "mcpRepository": "https://github.com/kkhomej33-netizen/noctua-b2b-mcp",
    "openDataIndex": "https://kkhomej33-netizen.github.io/noctua-open-index/",
    "mcpConfigGenerator": "https://kkhomej33-netizen.github.io/noctua-open-index/tools/mcp-config-generator.html",
    "openSourceCli": "https://github.com/kkhomej33-netizen/noctua-ecom-cli",
    "automationBlueprints": "https://github.com/kkhomej33-netizen/noctua-automation-blueprints",
    "googleAdsAlertsAction": "https://github.com/kkhomej33-netizen/google-ads-competitor-slack-alerts",
    "appStoreChurnRadarAction": "https://github.com/kkhomej33-netizen/app-store-churn-radar",
    "youtubeBuyerIntentAlertsAction": "https://github.com/kkhomej33-netizen/youtube-buyer-intent-alerts",
}

# MCP 工具名称到 Apify 云端九舰 Actor Slug 的映射表（严格保留旧 8 舰向后兼容，纯增量追加 YouTube 第 9 舰）
ACTOR_ENDPOINTS: dict[str, str] = {
    "search_ats_jobs": "kkhome~unified-ats-jobs",
    "discover_ecommerce_store_leads": "kkhome~store-tech-leads",
    "extract_app_reviews_and_churn_leads": "kkhome~shopify-chrome-app-reviews",
    "search_workday_jobs": "kkhome~workday-jobs-scraper",
    "search_sec_edgar_funding": "kkhome~sec-edgar-funding-leads",
    "search_yc_startups": "kkhome~yc-startup-founder-leads",
    "monitor_google_ads_transparency": "kkhome~google-ads-transparency-scraper",
    "monitor_app_store_reviews": "kkhome~google-play-reviews-scraper",
    "monitor_youtube_channels_comments": "kkhome~youtube-channel-comments-monitor",
}

# 26 个已正式上线公开预配置 Apify Public Task 模板元数据（旧 8 舰 22 个 + YouTube 新舰 4 个，全部与线上一致）
PUBLIC_TASKS_SPEC: list[dict[str, Any]] = [
    {
        "id": "us-shopify-woocommerce-klaviyo-emails",
        "title": "US Shopify & WooCommerce Stores Using Klaviyo (Verified Emails)",
        "mcpTool": "discover_ecommerce_store_leads",
        "actor": "kkhome/store-tech-leads",
        "taskId": "yxkgu8aDOlY6gXaKd",
        "storeUrl": "https://apify.com/kkhome/store-tech-leads",
        "taskUrl": "https://apify.com/kkhome/store-tech-leads/examples/us-shopify-woocommerce-klaviyo-emails",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/yxkgu8aDOlY6gXaKd/run-sync-get-dataset-items",
        "pricingUsdPer1K": 2.00,
        "recommendedPayload": {
            "countryFilter": "US",
            "requiredTech": "Klaviyo",
            "onlyShopifyPlus": False,
            "onlyWithEmail": True,
            "liveWebDiscovery": True,
            "skipPreviousStores": False,
            "maxResults": 25,
        },
    },
    {
        "id": "woocommerce-store-leads-verified-emails",
        "title": "WooCommerce Store Leads With Verified Emails & Tech Stack",
        "mcpTool": "discover_ecommerce_store_leads",
        "actor": "kkhome/store-tech-leads",
        "taskId": "wJvPMNDc8Ncijaaea",
        "storeUrl": "https://apify.com/kkhome/store-tech-leads",
        "taskUrl": "https://apify.com/kkhome/store-tech-leads/examples/woocommerce-store-leads-verified-emails",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/wJvPMNDc8Ncijaaea/run-sync-get-dataset-items",
        "pricingUsdPer1K": 2.00,
        "recommendedPayload": {
            "platformFilter": "woocommerce",
            "onlyShopifyPlus": False,
            "onlyWithEmail": True,
            "liveWebDiscovery": True,
            "skipPreviousStores": False,
            "maxResults": 50,
        },
    },
    {
        "id": "shopify-plus-missing-tiktok-pixel-leads",
        "title": "US Shopify Plus Stores Missing TikTok Pixel (Ad Agency Leads)",
        "mcpTool": "discover_ecommerce_store_leads",
        "actor": "kkhome/store-tech-leads",
        "taskId": "CpUByk7LXEMkkZKy6",
        "storeUrl": "https://apify.com/kkhome/store-tech-leads",
        "taskUrl": "https://apify.com/kkhome/store-tech-leads/examples/shopify-plus-missing-tiktok-pixel-leads",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/CpUByk7LXEMkkZKy6/run-sync-get-dataset-items",
        "pricingUsdPer1K": 2.00,
        "recommendedPayload": {
            "platformFilter": "shopify",
            "countryFilter": "US",
            "missingTech": "TikTok Pixel",
            "onlyShopifyPlus": True,
            "onlyWithEmail": True,
            "liveWebDiscovery": True,
            "skipPreviousStores": False,
            "maxResults": 50,
        },
    },
    {
        "id": "shopify-high-spend-gorgias-recharge-leads",
        "title": "High-Spend Shopify Stores Using Gorgias ($150+/mo SaaS Tier)",
        "mcpTool": "discover_ecommerce_store_leads",
        "actor": "kkhome/store-tech-leads",
        "taskId": "WgYmzShX64H9SRVUw",
        "storeUrl": "https://apify.com/kkhome/store-tech-leads",
        "taskUrl": "https://apify.com/kkhome/store-tech-leads/examples/shopify-high-spend-gorgias-recharge-leads",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/WgYmzShX64H9SRVUw/run-sync-get-dataset-items",
        "pricingUsdPer1K": 2.00,
        "recommendedPayload": {
            "platformFilter": "shopify",
            "requiredTech": "Gorgias",
            "minTechSpendUsd": 150,
            "onlyShopifyPlus": False,
            "onlyWithEmail": True,
            "liveWebDiscovery": True,
            "skipPreviousStores": False,
            "maxResults": 50,
        },
    },
    {
        "id": "fortune-500-workday-ai-engineering-jobs",
        "title": "Workday AI & Engineering Jobs: NVIDIA, Salesforce, Adobe",
        "mcpTool": "search_workday_jobs",
        "actor": "kkhome/workday-jobs-scraper",
        "taskId": "250LYC2dPGH4HBhzM",
        "storeUrl": "https://apify.com/kkhome/workday-jobs-scraper",
        "taskUrl": "https://apify.com/kkhome/workday-jobs-scraper/examples/fortune-500-workday-ai-engineering-jobs",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/250LYC2dPGH4HBhzM/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.00,
        "recommendedPayload": {
            "companies": ["NVIDIA", "Salesforce", "Adobe"],
            "searchQuery": "Engineer",
            "remoteOnly": False,
            "includeFullDescription": True,
            "skipPreviousJobs": False,
            "maxResultsPerCompany": 10,
            "maxResults": 25,
        },
    },
    {
        "id": "us-workday-jobs-150k-salary-filter",
        "title": "US Workday Jobs Paying $150K+ With Full JDs & Tech Signals",
        "mcpTool": "search_workday_jobs",
        "actor": "kkhome/workday-jobs-scraper",
        "taskId": "oHeedyzHB5gmFWMhK",
        "storeUrl": "https://apify.com/kkhome/workday-jobs-scraper",
        "taskUrl": "https://apify.com/kkhome/workday-jobs-scraper/examples/us-workday-jobs-150k-salary-filter",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/oHeedyzHB5gmFWMhK/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.00,
        "recommendedPayload": {
            "companies": ["NVIDIA", "Salesforce", "Adobe", "Workday", "Capital One"],
            "locationQuery": "United States",
            "minSalary": 150000,
            "remoteOnly": False,
            "includeFullDescription": True,
            "skipPreviousJobs": False,
            "maxResultsPerCompany": 15,
            "maxResults": 50,
        },
    },
    {
        "id": "shopify-app-churn-leads-with-emails",
        "title": "Klaviyo & Gorgias 1-3 Star Churn Leads & Shopify Store Emails",
        "mcpTool": "extract_app_reviews_and_churn_leads",
        "actor": "kkhome/shopify-chrome-app-reviews",
        "taskId": "lcfsQTh9dUzu2XxcJ",
        "storeUrl": "https://apify.com/kkhome/shopify-chrome-app-reviews",
        "taskUrl": "https://apify.com/kkhome/shopify-chrome-app-reviews/examples/shopify-app-churn-leads-with-emails",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/lcfsQTh9dUzu2XxcJ/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.00,
        "recommendedPayload": {
            "targets": [
                "https://apps.shopify.com/klaviyo-email-marketing",
                "https://apps.shopify.com/helpdesk",
            ],
            "platformFilter": "shopify",
            "minRating": 1,
            "maxRating": 3,
            "onlyBuiltForShopify": False,
            "onlyChurnSignals": False,
            "enrichMerchantLeads": True,
            "onlyWithMerchantEmail": False,
            "skipPreviousReviews": False,
            "maxReviewsPerApp": 15,
            "maxResults": 25,
        },
    },
    {
        "id": "shopify-app-store-category-benchmark",
        "title": "Shopify App Store Category Benchmark & Built for Shopify Audit",
        "mcpTool": "extract_app_reviews_and_churn_leads",
        "actor": "kkhome/shopify-chrome-app-reviews",
        "taskId": "fhCl4KzD8v3z8lKDb",
        "storeUrl": "https://apify.com/kkhome/shopify-chrome-app-reviews",
        "taskUrl": "https://apify.com/kkhome/shopify-chrome-app-reviews/examples/shopify-app-store-category-benchmark",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/fhCl4KzD8v3z8lKDb/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.00,
        "recommendedPayload": {
            "targets": [
                "https://apps.shopify.com/categories/marketing-and-conversion-email-marketing/all"
            ],
            "platformFilter": "shopify",
            "outputMode": "app_profiles_only",
            "onlyBuiltForShopify": False,
            "onlyChurnSignals": False,
            "enrichMerchantLeads": True,
            "onlyWithMerchantEmail": False,
            "skipPreviousReviews": False,
            "maxApps": 30,
            "maxResults": 30,
        },
    },
    {
        "id": "ai-engineering-hiring-signals-multi-ats",
        "title": "AI & Engineering Hiring Signals: Workday, Ashby & Greenhouse",
        "mcpTool": "search_ats_jobs",
        "actor": "kkhome/unified-ats-jobs",
        "taskId": "sSygyUqBdXLqwc9sr",
        "storeUrl": "https://apify.com/kkhome/unified-ats-jobs",
        "taskUrl": "https://apify.com/kkhome/unified-ats-jobs/examples/ai-engineering-hiring-signals-multi-ats",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/sSygyUqBdXLqwc9sr/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "targets": [
                "airtable.com",
                "mistral.ai",
                "https://jobs.ashbyhq.com/openai",
                "https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite",
            ],
            "searchQuery": "Engineer",
            "searchInDescription": False,
            "remoteOnly": False,
            "includeDescription": True,
            "maxResultsPerCompany": 10,
            "maxResults": 25,
        },
    },
    {
        "id": "greenhouse-jobs-batch-api-tech-signals",
        "title": "Greenhouse Jobs Batch API: Live Roles, Salaries & Tech",
        "mcpTool": "search_ats_jobs",
        "actor": "kkhome/unified-ats-jobs",
        "taskId": "kDsUzut8zpTpCwg8E",
        "storeUrl": "https://apify.com/kkhome/unified-ats-jobs",
        "taskUrl": "https://apify.com/kkhome/unified-ats-jobs/examples/greenhouse-jobs-batch-api-tech-signals",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/kDsUzut8zpTpCwg8E/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "targets": [
                "stripe.com",
                "airbnb.com",
                "figma.com",
                "databricks.com",
                "coinbase.com",
            ],
            "searchQuery": "Engineer",
            "searchInDescription": False,
            "postedWithinDays": 0,
            "remoteOnly": False,
            "includeDescription": True,
            "maxResultsPerCompany": 15,
            "maxResults": 50,
        },
    },
    {
        "id": "newly-funded-us-startups-form-d-1m-50m",
        "title": "Newly Funded US Startups ($1M-$50M SEC Form D + Emails)",
        "mcpTool": "search_sec_edgar_funding",
        "actor": "kkhome/sec-edgar-funding-leads",
        "taskId": "8kvfgzYhll3hq45fk",
        "storeUrl": "https://apify.com/kkhome/sec-edgar-funding-leads",
        "taskUrl": "https://apify.com/kkhome/sec-edgar-funding-leads/examples/newly-funded-us-startups-form-d-1m-50m",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/8kvfgzYhll3hq45fk/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "mode": "form_d_leads",
            "minOfferingAmount": 1000000,
            "maxOfferingAmount": 50000000,
            "excludePooledFunds": True,
            "enrichCompanyWebsite": True,
            "maxResults": 50,
        },
    },
    {
        "id": "sp500-sec-10k-10q-xbrl-financials",
        "title": "NVIDIA, Apple & Microsoft 10-K/10-Q Filings & XBRL Metrics",
        "mcpTool": "search_sec_edgar_funding",
        "actor": "kkhome/sec-edgar-funding-leads",
        "taskId": "wA35NC9DNszANfB0R",
        "storeUrl": "https://apify.com/kkhome/sec-edgar-funding-leads",
        "taskUrl": "https://apify.com/kkhome/sec-edgar-funding-leads/examples/sp500-sec-10k-10q-xbrl-financials",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/wA35NC9DNszANfB0R/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "mode": "company_filings",
            "companies": ["NVDA", "AAPL", "MSFT"],
            "filingTypes": ["10-K", "10-Q", "8-K", "S-1"],
            "maxResults": 50,
        },
    },
    {
        "id": "yc-latest-batches-hiring-startups-emails",
        "title": "Latest YC Batch Startups Actively Hiring (Emails & ATS)",
        "mcpTool": "search_yc_startups",
        "actor": "kkhome/yc-startup-founder-leads",
        "taskId": "CMIO9N4LDO5y97JWn",
        "storeUrl": "https://apify.com/kkhome/yc-startup-founder-leads",
        "taskUrl": "https://apify.com/kkhome/yc-startup-founder-leads/examples/yc-latest-batches-hiring-startups-emails",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/CMIO9N4LDO5y97JWn/run-sync-get-dataset-items",
        "pricingUsdPer1K": 2.00,
        "recommendedPayload": {
            "batches": ["F26", "S26", "W26"],
            "onlyHiring": True,
            "minTeamSize": 5,
            "enrichWebsiteAndContacts": True,
            "maxResults": 50,
        },
    },
    {
        "id": "us-yc-ai-startups-verified-emails-tech",
        "title": "US Y Combinator AI Startups With Verified Emails & Tech",
        "mcpTool": "search_yc_startups",
        "actor": "kkhome/yc-startup-founder-leads",
        "taskId": "qsdg44hytsyiAQbHu",
        "storeUrl": "https://apify.com/kkhome/yc-startup-founder-leads",
        "taskUrl": "https://apify.com/kkhome/yc-startup-founder-leads/examples/us-yc-ai-startups-verified-emails-tech",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/qsdg44hytsyiAQbHu/run-sync-get-dataset-items",
        "pricingUsdPer1K": 2.00,
        "recommendedPayload": {
            "searchQuery": "AI",
            "regions": ["United States"],
            "onlyHiring": False,
            "onlyTopCompanies": False,
            "enrichWebsiteAndContacts": True,
            "skipPreviousCompanies": False,
            "maxResults": 50,
        },
    },
    {
        "id": "google-ads-transparency-by-domain",
        "title": "Google Ads Transparency Creatives by Domain (Search, Display & Video)",
        "mcpTool": "monitor_google_ads_transparency",
        "actor": "kkhome/google-ads-transparency-scraper",
        "taskId": "LJrK34ihSRP4vanee",
        "storeUrl": "https://apify.com/kkhome/google-ads-transparency-scraper",
        "taskUrl": "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-transparency-by-domain",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/LJrK34ihSRP4vanee/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.95,
        "recommendedPayload": {
            "domain": "shopify.com",
            "region": "US",
            "format": "ALL",
            "onlyNewAds": False,
            "includeCreativeDetails": False,
            "enrichLandingPages": False,
            "maxResults": 25,
        },
    },
    {
        "id": "google-ads-competitor-video-ads",
        "title": "Google & YouTube Competitor Video Ads Tracker",
        "mcpTool": "monitor_google_ads_transparency",
        "actor": "kkhome/google-ads-transparency-scraper",
        "taskId": "M5W1Yqc1eBkfUCd0E",
        "storeUrl": "https://apify.com/kkhome/google-ads-transparency-scraper",
        "taskUrl": "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-competitor-video-ads",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/M5W1Yqc1eBkfUCd0E/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.95,
        "recommendedPayload": {
            "domain": "shopify.com",
            "region": "US",
            "format": "VIDEO",
            "daysBack": 30,
            "onlyNewAds": False,
            "maxResults": 25,
        },
    },
    {
        "id": "google-ads-eu-dsa-monitor",
        "title": "EU DSA Google Ads Impression Ranges & Compliance Monitor",
        "mcpTool": "monitor_google_ads_transparency",
        "actor": "kkhome/google-ads-transparency-scraper",
        "taskId": "03KG4lhBHjAr6US9l",
        "storeUrl": "https://apify.com/kkhome/google-ads-transparency-scraper",
        "taskUrl": "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-eu-dsa-monitor",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/03KG4lhBHjAr6US9l/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.95,
        "recommendedPayload": {
            "domain": "shopify.com",
            "region": "DE",
            "format": "ALL",
            "includeCreativeDetails": True,
            "onlyNewAds": False,
            "maxResults": 25,
        },
    },
    {
        "id": "google-ads-landing-page-utm-audit",
        "title": "Google Ads Landing-Page UTM & Ad Pixel Audit (Direct 64KB)",
        "mcpTool": "monitor_google_ads_transparency",
        "actor": "kkhome/google-ads-transparency-scraper",
        "taskId": "fPE2gZDREhTiUbjEw",
        "storeUrl": "https://apify.com/kkhome/google-ads-transparency-scraper",
        "taskUrl": "https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-landing-page-utm-audit",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/fPE2gZDREhTiUbjEw/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.95,
        "recommendedPayload": {
            "domain": "shopify.com",
            "region": "US",
            "format": "TEXT",
            "enrichLandingPages": True,
            "onlyNewAds": False,
            "maxResults": 25,
        },
    },
    {
        "id": "google-play-1-to-3-star-churn-monitor",
        "title": "Google Play 1-3 Star Churn & Complaint Monitor",
        "mcpTool": "monitor_app_store_reviews",
        "actor": "kkhome/google-play-reviews-scraper",
        "taskId": "GsoQuPyvJzrVSVoDl",
        "storeUrl": "https://apify.com/kkhome/google-play-reviews-scraper",
        "taskUrl": "https://apify.com/kkhome/google-play-reviews-scraper/examples/google-play-1-to-3-star-churn-monitor",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/GsoQuPyvJzrVSVoDl/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.30,
        "recommendedPayload": {
            "apps": ["com.spotify.music"],
            "minStars": 1,
            "maxStars": 3,
            "sort": "newest",
            "country": "us",
            "lang": "en",
            "onlyNewReviews": False,
            "includeAppDetails": True,
            "maxReviews": 30,
        },
    },
    {
        "id": "apple-app-store-competitor-reviews",
        "title": "Apple App Store Competitor Negative Reviews Extractor",
        "mcpTool": "monitor_app_store_reviews",
        "actor": "kkhome/google-play-reviews-scraper",
        "taskId": "JG6D9qG0VCrRzFr8k",
        "storeUrl": "https://apify.com/kkhome/google-play-reviews-scraper",
        "taskUrl": "https://apify.com/kkhome/google-play-reviews-scraper/examples/apple-app-store-competitor-reviews",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/JG6D9qG0VCrRzFr8k/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.30,
        "recommendedPayload": {
            "apps": ["324684580"],
            "minStars": 1,
            "maxStars": 3,
            "sort": "newest",
            "country": "us",
            "lang": "en",
            "onlyNewReviews": False,
            "includeAppDetails": True,
            "maxReviews": 30,
        },
    },
    {
        "id": "ios-android-dual-store-pain-tracker",
        "title": "iOS & Android Dual-Store Unified Pain-Tag Tracker",
        "mcpTool": "monitor_app_store_reviews",
        "actor": "kkhome/google-play-reviews-scraper",
        "taskId": "mTlVacnNV8Uep6T9T",
        "storeUrl": "https://apify.com/kkhome/google-play-reviews-scraper",
        "taskUrl": "https://apify.com/kkhome/google-play-reviews-scraper/examples/ios-android-dual-store-pain-tracker",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/mTlVacnNV8Uep6T9T/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.30,
        "recommendedPayload": {
            "apps": ["com.spotify.music", "324684580"],
            "minStars": 1,
            "maxStars": 3,
            "sort": "newest",
            "country": "us",
            "lang": "en",
            "onlyNewReviews": True,
            "monitorKey": "dual-store-pain-tracker",
            "includeAppDetails": True,
            "maxReviews": 100,
        },
    },
    {
        "id": "app-version-crash-regression-monitor",
        "title": "Mobile App Version Crash Regression Monitor (1-2 Star)",
        "mcpTool": "monitor_app_store_reviews",
        "actor": "kkhome/google-play-reviews-scraper",
        "taskId": "Gb95CWE9iOrreyQwn",
        "storeUrl": "https://apify.com/kkhome/google-play-reviews-scraper",
        "taskUrl": "https://apify.com/kkhome/google-play-reviews-scraper/examples/app-version-crash-regression-monitor",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/Gb95CWE9iOrreyQwn/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.30,
        "recommendedPayload": {
            "apps": ["com.spotify.music"],
            "minStars": 1,
            "maxStars": 2,
            "sort": "newest",
            "painTagFilter": "crash_bug",
            "country": "us",
            "lang": "en",
            "onlyNewReviews": False,
            "includeAppDetails": True,
            "maxReviews": 50,
        },
    },
    {
        "id": "youtube-channel-videos-monitor",
        "title": "YouTube Channel New Videos Monitor (Incremental onlyNewVideos)",
        "mcpTool": "monitor_youtube_channels_comments",
        "actor": "kkhome/youtube-channel-comments-monitor",
        "taskId": "W9xxF2J1ayrCVdPX2",
        "storeUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor",
        "taskUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-channel-videos-monitor",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/W9xxF2J1ayrCVdPX2/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "channels": ["@GoogleDevelopers", "@OpenAI"],
            "maxVideosPerChannel": 30,
            "includeComments": False,
            "onlyNewVideos": True,
            "stateKey": "channel-uploads-daily",
        },
    },
    {
        "id": "youtube-comments-newest-scraper",
        "title": "YouTube Comments Scraper — Newest First (256MB, from $0.45/1K)",
        "mcpTool": "monitor_youtube_channels_comments",
        "actor": "kkhome/youtube-channel-comments-monitor",
        "taskId": "v3ZA54eDdb7UfzigW",
        "storeUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor",
        "taskUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-comments-newest-scraper",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/v3ZA54eDdb7UfzigW/run-sync-get-dataset-items",
        "pricingUsdPer1K": 0.80,
        "recommendedPayload": {
            "channels": ["@GoogleDevelopers"],
            "maxVideosPerChannel": 5,
            "includeComments": True,
            "maxVideosWithComments": 2,
            "maxCommentsPerVideo": 60,
            "commentSort": "newest",
            "signalFilter": "all",
        },
    },
    {
        "id": "youtube-buyer-intent-lead-radar",
        "title": "YouTube Buyer-Intent Comment Lead Radar (Zero-LLM Scoring)",
        "mcpTool": "monitor_youtube_channels_comments",
        "actor": "kkhome/youtube-channel-comments-monitor",
        "taskId": "RZbK8avvX4ZflSmh4",
        "storeUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor",
        "taskUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-buyer-intent-lead-radar",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/RZbK8avvX4ZflSmh4/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "channels": ["@GoogleDevelopers"],
            "maxVideosPerChannel": 10,
            "includeComments": True,
            "maxVideosWithComments": 3,
            "maxCommentsPerVideo": 80,
            "commentSort": "newest",
            "signalFilter": "buyer_intent",
            "minUrgencyScore": 45,
            "onlyNewComments": True,
            "stateKey": "buyer-intent-leads",
        },
    },
    {
        "id": "youtube-competitor-pain-monitor",
        "title": "YouTube Competitor Channel & Pain-Point Alert Monitor",
        "mcpTool": "monitor_youtube_channels_comments",
        "actor": "kkhome/youtube-channel-comments-monitor",
        "taskId": "oU4oy8baCYaGz1zML",
        "storeUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor",
        "taskUrl": "https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-competitor-pain-monitor",
        "syncRunEndpoint": "https://api.apify.com/v2/actor-tasks/oU4oy8baCYaGz1zML/run-sync-get-dataset-items",
        "pricingUsdPer1K": 1.50,
        "recommendedPayload": {
            "channels": ["@GoogleDevelopers"],
            "maxVideosPerChannel": 10,
            "includeComments": True,
            "maxVideosWithComments": 3,
            "maxCommentsPerVideo": 80,
            "commentSort": "newest",
            "signalFilter": "pain_point",
            "minUrgencyScore": 35,
            "onlyNewVideos": True,
            "onlyNewComments": True,
            "stateKey": "competitor-pain-radar",
        },
    },
]

# 按 MCP 工具映射首个旗舰 Public Task，同时按任务 ID 建立索引以便精准引用
_TOOL_TO_TASK: dict[str, dict[str, Any]] = {}
_TASK_BY_ID: dict[str, dict[str, Any]] = {}
for _task_item in PUBLIC_TASKS_SPEC:
    _TOOL_TO_TASK.setdefault(_task_item["mcpTool"], _task_item)
    _TASK_BY_ID[_task_item["id"]] = _task_item

# 暴露给 MCP 客户端与自省扫描器的九大工具及完整安全注解
TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "search_ats_jobs",
        "description": (
            "Query 780,000+ live verified job postings across 4,060+ employers on 7 ATS platforms "
            "(Workday, Greenhouse, Ashby, Lever, SmartRecruiters, Recruitee, Workable) or resolve "
            "bare company domains (e.g. 'stripe.com', 'mistral.ai') into active roles, normalized "
            "salaries, and 95+ B2B technographic buying signals ($1.50/1K)."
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
                    "description": "Optional list of bare company domains (e.g. 'mistral.ai'), career URLs, or ATS board URLs. Leave empty to search across the built-in 4,060+ company index.",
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
                    "description": "Maximum number of job records to return (1-50000).",
                    "minimum": 1,
                    "maximum": 50000,
                    "default": 20,
                },
            },
        },
    },
    {
        "name": "discover_ecommerce_store_leads",
        "description": (
            "Discover verified B2B ecommerce leads across 68,100+ active indexed storefronts "
            "(53,259 Shopify + 14,854 custom-domain WooCommerce) plus live web niche search, "
            "or enrich a list of domains with contact emails (incl. Cloudflare decryption), phones, "
            "postal addresses, 85+ installed SaaS apps, Shopify OS 2.0 Web Pixels, Shopify Plus status, "
            "and estimated monthly SaaS tech spend ($2.00/1K)."
        ),
        "annotations": {
            "title": "Discover & Enrich 68,100+ Shopify / WooCommerce Store Leads",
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
                    "description": "Optional list of store domains to enrich directly. Leave empty to discover stores across 68,100+ active storefronts by niche/tech criteria.",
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
                    "description": "Two-letter ISO country code (e.g. 'US', 'GB', 'AU', 'CA', 'DE') or currency code.",
                },
                "requiredTech": {
                    "type": "string",
                    "description": "Comma-separated apps or pixels that must be installed (e.g. 'Klaviyo, Meta Pixel', 'Gorgias').",
                },
                "missingTech": {
                    "type": "string",
                    "description": "Apps or pixels that must NOT be installed (ideal for agency pitch lists, e.g. 'TikTok Pixel').",
                },
                "requiredSocial": {
                    "type": "string",
                    "enum": [
                        "none",
                        "any",
                        "instagram",
                        "tiktok",
                        "facebook",
                        "youtube",
                        "linkedin",
                        "pinterest",
                        "twitter",
                    ],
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
                    "description": "Minimum estimated monthly software spend in USD based on 85+ detected paid apps (e.g. 100).",
                    "minimum": 0,
                    "default": 0,
                },
                "onlyWithEmail": {
                    "type": "boolean",
                    "description": "Return only stores with at least one verified contact email.",
                    "default": True,
                },
                "liveWebDiscovery": {
                    "type": "boolean",
                    "description": "Automatically discover fresh niche stores from the live web whenever the built-in 68,100+ index has fewer matches than maxResults.",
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
                    "description": "Maximum number of store leads to return (1-10000).",
                    "minimum": 1,
                    "maximum": 10000,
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
                "maxApps": {
                    "type": "integer",
                    "description": "Maximum number of apps or extensions to scan (1-100).",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 5,
                },
                "maxReviewsPerApp": {
                    "type": "integer",
                    "description": "Maximum matching reviews to collect per app/extension (1-1000).",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 30,
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Maximum items to return (1-10000).",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 20,
                },
            },
        },
    },
    {
        "name": "search_workday_jobs",
        "description": (
            "Scrape live Workday career portals (myworkdayjobs.com) via pure Workday CXS JSON APIs "
            "by company name (e.g. 'NVIDIA', 'Salesforce', 'Adobe', 'RTX', 'Walmart'), bare domain ('nvidia.com'), "
            "or direct Workday URL — OR leave companies empty to search across 1,514+ pre-verified "
            "Fortune 500 & tech Workday portals (550,000+ active jobs) with normalized Pay Transparency salaries, "
            "95+ B2B tech stack signals, and cross-run deduplication ($1.00/1K)."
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
                        "Optional list of company names or aliases ('NVIDIA', 'Adobe', 'RTX', 'Walmart'), bare domains "
                        "('salesforce.com'), or full myworkdayjobs.com URLs. Leave empty to search across "
                        "all 1,514+ pre-verified Fortune 500 Workday portals."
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
                    "description": "Minimum annualized salary threshold in USD equivalent (e.g. 150000). Multi-currency & hourly bands are annualized automatically.",
                    "default": 0,
                },
                "includeFullDescription": {
                    "type": "boolean",
                    "description": "Fetch full plain-text job description, normalized salaries, and 95+ B2B tech signals.",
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
                    "description": "Hard cap on total Workday jobs returned (1-10000).",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 25,
                },
            },
        },
    },
    {
        "name": "search_sec_edgar_funding",
        "description": (
            "Dual-mode official SEC EDGAR intelligence engine (256 MB pure HTTP, zero API keys): "
            "(1) 'form_d_leads' (default) extracts newly funded US startups directly from live SEC Form D XML filings "
            "with offering amounts, amount sold, executives, 506(b)/506(c) exemptions, operating-startup filter, "
            "and optional polite website/email enrichment; "
            "(2) 'company_filings' fetches 10-K, 10-Q, 8-K, and S-1 filings plus normalized XBRL financial summaries "
            "(Revenue, Net Income, Cash) by ticker, CIK, or company name ($1.50/1K)."
        ),
        "annotations": {
            "title": "Search SEC EDGAR Form D Funding Leads & Public Filings",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": ["form_d_leads", "company_filings"],
                    "description": "Choose 'form_d_leads' to discover newly funded private companies from SEC Form D XML filings, or 'company_filings' to extract 10-K / 10-Q / 8-K / S-1 filings and XBRL financial metrics for public companies.",
                    "default": "form_d_leads",
                },
                "searchQuery": {
                    "type": "string",
                    "description": "[Form D] Optional full-text query sent to SEC EDGAR EFTS (e.g. 'AI', 'Software', 'Biotech', 'Robotics', 'Healthcare'). Leave empty to pull all newest Form D filings in the selected date window.",
                    "default": "",
                },
                "daysBack": {
                    "type": "integer",
                    "description": "Number of UTC days to look back from today. Leave at 0 for smart mode default (automatically 14 days for Form D funding leads, and all recent filings for Company Filings mode).",
                    "minimum": 0,
                    "maximum": 365,
                    "default": 0,
                },
                "includeAmendments": {
                    "type": "boolean",
                    "description": "[Form D] When disabled (default), extracts only brand-new initial Form D notices. Enable to also include Form D/A filing amendments.",
                    "default": False,
                },
                "minOfferingAmount": {
                    "type": "integer",
                    "description": "[Form D] Minimum offering amount in USD (0 = any, e.g. 1000000 for $1M+ raises).",
                    "minimum": 0,
                    "maximum": 10000000000,
                    "default": 0,
                },
                "maxOfferingAmount": {
                    "type": "integer",
                    "description": "[Form D] Optional upper bound in USD (0 = no cap, e.g. 50000000 to focus on $1M-$50M startup funding rounds).",
                    "minimum": 0,
                    "maximum": 10000000000,
                    "default": 0,
                },
                "industryGroups": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "[Form D] Optional case-insensitive substring filter on SEC Form D industryGroup (e.g. 'Technology', 'Biotechnology', 'Health Care').",
                    "default": [],
                },
                "excludePooledFunds": {
                    "type": "boolean",
                    "description": "[Form D] Enable for B2B sales and recruiting pipelines to filter out hedge/VC pooled investment vehicles, SPVs, and Section 3(c) funds so only operating startups remain.",
                    "default": False,
                },
                "states": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "[Form D] Optional list of 2-letter US state codes (e.g. 'CA', 'NY', 'TX', 'MA', 'WA', 'DE').",
                    "default": [],
                },
                "exemptions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "[Form D] Optional filter by SEC Regulation D exemptions such as '506(b)', '506(c)', or '504'.",
                    "default": [],
                },
                "enrichCompanyWebsite": {
                    "type": "boolean",
                    "description": "[Form D] Politely probe candidate public corporate homepages over pure HTTP (strictly skipping any access or anti-bot gates) to extract public business emails, basic B2B tech stack signals, and LinkedIn/X/GitHub links.",
                    "default": False,
                },
                "companies": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "[Company Filings] Mix stock tickers ('NVDA', 'AAPL', 'MSFT', 'PLTR'), CIK numbers ('0001045810', '320193'), or company names ('NVIDIA', 'Apple'). Defaults to ['NVDA', 'AAPL'] when left empty in company_filings mode.",
                    "default": [],
                },
                "filingTypes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "[Company Filings] SEC filing form codes to extract (e.g. '10-K', '10-Q', '8-K', 'S-1', '20-F', 'DEF 14A', '4').",
                    "default": ["10-K", "10-Q", "8-K", "S-1"],
                },
                "includeFinancialSummary": {
                    "type": "boolean",
                    "description": "[Company Filings] Fetch SEC XBRL companyfacts to attach latest annual & quarterly Revenue, Net Income, Cash & Equivalents, Operating Income, and Total Assets to every filing record.",
                    "default": True,
                },
                "maxFilingsPerCompany": {
                    "type": "integer",
                    "description": "[Company Filings] Maximum matching SEC filings to return per requested company.",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 10,
                },
                "skipPreviousFilings": {
                    "type": "boolean",
                    "description": "Persist delivered SEC accession numbers for cross-run deduplication on recurring schedules.",
                    "default": False,
                },
                "dedupListName": {
                    "type": "string",
                    "description": "Separate deduplication bucket name for distinct client pipelines.",
                    "default": "default",
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Hard cap on total SEC filings delivered in this run (1-10000; Apify Free tier previews up to 15 full-quality filings per run).",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 25,
                },
            },
        },
    },
    {
        "name": "search_yc_startups",
        "description": (
            "Query the daily-synced directory of 6,400+ Y Combinator startups by batch (e.g. 'W27', 'F26', 'S26', 'W26'), "
            "industry, tags, keyword, status, hiring intent, YC Top Companies, team size, and region — with built-in "
            "polite pure-HTTP website enrichment for verified public business emails, LinkedIn/X/GitHub links, "
            "ATS hiring boards (Ashby, Greenhouse, Lever, Workable, Workday), and 35+ B2B tech stack signals ($2.00/1K)."
        ),
        "annotations": {
            "title": "Search 6,400+ Y Combinator Startups, Emails & ATS Signals",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "batches": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional YC batch filter supporting short codes and full names (e.g. 'W27', 'F26', 'S26', 'X26', 'W26', 'Winter 2026'). Leave empty to search across all batches.",
                    "default": [],
                },
                "industries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional YC industries or sub-industries (e.g. 'B2B', 'Fintech', 'Healthcare', 'Industrials', 'Consumer', 'Security'). Multiple values match with OR logic.",
                    "default": [],
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional YC topic tags (e.g. 'AI', 'SaaS', 'Developer Tools', 'Generative AI', 'Open Source', 'Robotics'). Multiple values match with OR logic.",
                    "default": [],
                },
                "searchQuery": {
                    "type": "string",
                    "description": "Full-text keyword search across company name, one-liner, long description, industries, and tags (e.g. 'AI', 'voice agent', 'payments', 'kubernetes').",
                    "default": "",
                },
                "status": {
                    "type": "string",
                    "enum": ["Active", "Acquired", "Public", "Inactive", "Any"],
                    "description": "Filter YC companies by current operating status. Defaults to 'Active'.",
                    "default": "Active",
                },
                "onlyHiring": {
                    "type": "boolean",
                    "description": "Keep only YC companies actively hiring right now (isHiring = true).",
                    "default": False,
                },
                "onlyTopCompanies": {
                    "type": "boolean",
                    "description": "Restrict results to YC's official Top Companies list.",
                    "default": False,
                },
                "minTeamSize": {
                    "type": "integer",
                    "description": "Minimum reported headcount (0 = any, e.g. 10 for post-seed / Series A+ startups).",
                    "minimum": 0,
                    "maximum": 100000,
                    "default": 0,
                },
                "maxTeamSize": {
                    "type": "integer",
                    "description": "Optional upper headcount limit (0 = no cap, e.g. 200).",
                    "minimum": 0,
                    "maximum": 100000,
                    "default": 0,
                },
                "regions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional region, country, or city filter (e.g. 'United States', 'San Francisco', 'New York', 'Europe', 'United Kingdom', 'Remote'; supports aliases like 'US', 'UK', 'SF', 'NYC').",
                    "default": [],
                },
                "sortBy": {
                    "type": "string",
                    "enum": ["newest_batch", "team_size_desc", "team_size_asc", "launched_desc"],
                    "description": "Control how matching YC companies are ordered before applying maxResults.",
                    "default": "newest_batch",
                },
                "enrichWebsiteAndContacts": {
                    "type": "boolean",
                    "description": "Politely probe each matched company's public website over pure HTTP (strictly skipping anti-bot gates and parked domains) to extract public business emails, LinkedIn/X/GitHub links, Ashby/Greenhouse/Lever/Workable/Workday ATS URLs, and B2B tech stack signals.",
                    "default": True,
                },
                "skipPreviousCompanies": {
                    "type": "boolean",
                    "description": "Persist delivered YC company IDs for cross-run deduplication on recurring schedules.",
                    "default": False,
                },
                "dedupListName": {
                    "type": "string",
                    "description": "Separate deduplication bucket name for distinct client pipelines.",
                    "default": "default",
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Hard cap on total YC companies delivered in this run (1-10000; Apify Free tier previews up to 15 full-quality companies per run).",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 25,
                },
            },
        },
    },
    {
        "name": "monitor_google_ads_transparency",
        "description": (
            "Monitor public Google Ads Transparency Center creatives (Search TEXT, Display IMAGE, and YouTube VIDEO) "
            "via pure-HTTP RPC (256 MB RAM, zero headless browsers). Query by single domain, multi-domain batch, "
            "advertiserName, or AR... advertiserIds across global or 27 EU DSA regions — with cross-run onlyNewAds "
            "deduplication (Named KVS 'seen_creatives'), optional EU DSA impression ranges (includeCreativeDetails), "
            "and optional 64KB direct HTTP landing-page UTM & pixel enrichment ($0.95->0.65/1K + $0.002 start + $0.001 landing)."
        ),
        "annotations": {
            "title": "Monitor Google Ads Transparency Creatives & Landing Pages",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Primary advertiser website domain to query (e.g. 'shopify.com', 'nike.com', 'hubspot.com'). Leave empty if using 'domains', 'advertiserName', or 'advertiserIds'. Defaults to 'shopify.com' when all target fields are empty.",
                    "default": "",
                },
                "domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Multiple domains to track in one run (e.g. ['shopify.com', 'nike.com']). Multi-target batching (>1 target) is capped to a 3-ad preview on the Free Apify tier; paid plans unlock full multi-domain monitoring.",
                    "default": [],
                },
                "advertiserName": {
                    "type": "string",
                    "description": "Search Google Ads Transparency verified advertisers by legal or brand name (e.g. 'Shopify Inc.', 'Nike'). Automatically resolves matching AR advertiser IDs via SearchSuggestions.",
                    "default": "",
                },
                "advertiserIds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Exact Google Ads Transparency Advertiser IDs matching ^AR\\d{20}$ (e.g. ['AR01625195283841286145']).",
                    "default": [],
                },
                "region": {
                    "type": "string",
                    "enum": [
                        "ALL",
                        "US",
                        "GB",
                        "CA",
                        "AU",
                        "DE",
                        "FR",
                        "NL",
                        "ES",
                        "IT",
                        "BE",
                        "SE",
                        "PL",
                        "AT",
                        "IE",
                        "CH",
                        "JP",
                        "SG",
                        "IN",
                        "BR",
                        "MX",
                    ],
                    "description": "Two-letter ISO country code (e.g. 'US', 'GB', 'DE', 'FR', 'CA', 'AU', 'NL', 'ES', 'IT', 'JP') or 'ALL' for global ads. EU countries expose DSA impression ranges when details are enabled.",
                    "default": "ALL",
                },
                "format": {
                    "type": "string",
                    "enum": ["ALL", "TEXT", "IMAGE", "VIDEO"],
                    "description": "Filter ads by Google Ads creative format: ALL, TEXT (Search), IMAGE (Display), or VIDEO (YouTube / Demand Gen).",
                    "default": "ALL",
                },
                "daysBack": {
                    "type": "integer",
                    "description": "Limit creatives to ads shown within the last N UTC days (e.g. 7, 30, 90). Set 0 to return all available creatives regardless of date.",
                    "minimum": 0,
                    "maximum": 3650,
                    "default": 0,
                },
                "onlyNewAds": {
                    "type": "boolean",
                    "description": "Persist seen Creative IDs in Apify Named Key-Value Store ('seen_creatives') across scheduled runs and emit only newly launched ads with isNewAd=true. Capped to 3 preview ads on the Free Apify tier.",
                    "default": False,
                },
                "monitorName": {
                    "type": "string",
                    "description": "Separate deduplication bucket inside the 'seen_creatives' Key-Value Store for independent competitor monitors or client alerts.",
                    "default": "default",
                },
                "includeCreativeDetails": {
                    "type": "boolean",
                    "description": "Optional extra lookup per creative to attach additional preview variants, EU DSA regional impression ranges, and targeting disclosure flags. Increases RPC volume and is capped to 3 preview ads on the Free tier.",
                    "default": False,
                },
                "enrichLandingPages": {
                    "type": "boolean",
                    "description": "OFF by default. When enabled, performs direct HTTP-only streaming reads (strictly capped at 64KB or </head>, zero residential proxy, gracefully marking WAF/CAPTCHA pages as 'waf_blocked') to extract final redirect URL, UTM parameters, <title>, and ad pixel tags. Billed separately as 'landing-page-enriched' ($0.001/page) and capped to 3 preview ads on the Free tier.",
                    "default": False,
                },
                "maxResults": {
                    "type": "integer",
                    "description": "Maximum total ad creatives delivered in this run (up to 10,000 on paid Apify plans). Free Apify tier is capped at 25 ads for basic single-target runs, or 3 ads when premium features are enabled.",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 50,
                },
                "maxTotalBytes": {
                    "type": "integer",
                    "description": "Hard bandwidth safeguard per run (default 8 MB = 8,388,608 bytes) across RPC and optional landing-page reads to guarantee predictable, ultra-low cost.",
                    "minimum": 65536,
                    "maximum": 104857600,
                    "default": 8388608,
                },
                "proxyConfiguration": {
                    "type": "object",
                    "description": "Optional Apify Proxy settings applied strictly to tiny Google Ads Transparency RPC JSON calls (~358 bytes/ad). Landing-page enrichment is hardcoded direct HTTP only and never routes through any proxy.",
                    "default": {"useApifyProxy": False},
                },
            },
        },
    },
    {
        "name": "monitor_app_store_reviews",
        "description": (
            "Extract and monitor structured user reviews from both Google Play Store and Apple App Store via pure HTTP "
            "(256 MB RAM, zero headless browsers) with auto-detected store IDs/URLs, unified Android + iOS output schema, "
            "7 zero-LLM multilingual pain-point tags (crash_bug, billing_subscription, login_auth, performance_lag, "
            "ads_spam, missing_feature, customer_support), version crash regression summaries, and cross-run "
            "onlyNewReviews deduplication ($0.30/1K + $0.003 start + $0.002 app detail)."
        ),
        "annotations": {
            "title": "Monitor Google Play & Apple App Store Reviews & Churn Pain",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "apps": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Paste one or more Google Play package names (e.g. 'com.spotify.music'), Apple App Store numeric IDs (e.g. '324684580'), or full store URLs ('https://play.google.com/store/apps/details?id=...', 'https://apps.apple.com/us/app/.../id324684580'). Store platform is auto-detected. Free Apify tier allows 1 app (up to 30 reviews); paid plans unlock multi-app competitor comparison.",
                    "default": ["com.spotify.music"],
                },
                "maxReviews": {
                    "type": "integer",
                    "description": "Maximum total reviews to output across all target apps in this run (up to 10,000 on paid Apify plans; free Apify tier supports up to 30 basic reviews for 1 app, or up to 3 preview items when testing premium modes).",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 100,
                },
                "maxReviewsPerApp": {
                    "type": "integer",
                    "description": "Maximum matching reviews to extract per app. Apple App Store public RSS supports up to 500 recent reviews per country/sort.",
                    "minimum": 1,
                    "maximum": 5000,
                    "default": 100,
                },
                "sort": {
                    "type": "string",
                    "enum": ["newest", "relevant", "rating"],
                    "description": "How reviews are ordered before extraction. On Apple App Store, 'newest' maps to mostrecent and 'relevant'/'rating' map to mosthelpful.",
                    "default": "newest",
                },
                "minStars": {
                    "type": "integer",
                    "description": "Lowest star rating to include (1 = 1-star reviews).",
                    "minimum": 1,
                    "maximum": 5,
                    "default": 1,
                },
                "maxStars": {
                    "type": "integer",
                    "description": "Highest star rating to include. Set to 3 to monitor 1-3 star complaints and crash spikes, or 5 to extract all ratings.",
                    "minimum": 1,
                    "maximum": 5,
                    "default": 5,
                },
                "country": {
                    "type": "string",
                    "description": "Two-letter country code for Google Play (gl) and Apple App Store storefront (e.g. 'us', 'gb', 'de', 'jp', 'br', 'kr', 'cn').",
                    "default": "us",
                },
                "lang": {
                    "type": "string",
                    "description": "Two-letter language code for Google Play reviews (e.g. 'en', 'zh', 'ja', 'ko', 'es', 'pt', 'de', 'fr').",
                    "default": "en",
                },
                "onlyNewReviews": {
                    "type": "boolean",
                    "description": "Premium monitoring feature: tracks seen review IDs in a named Apify Key-Value Store across scheduled runs and outputs only newly posted reviews. Ideal for daily competitor 1-3 star alert pipelines. Paid Apify plan unlocks full incremental volume (free tier capped at 3 preview items).",
                    "default": False,
                },
                "dedupStoreName": {
                    "type": "string",
                    "description": "Apify named Key-Value Store where seen review IDs are persisted across runs when onlyNewReviews is enabled.",
                    "default": "noctua-mobile-reviews-state",
                },
                "monitorKey": {
                    "type": "string",
                    "description": "Optional namespace key inside the named Key-Value Store so multiple schedules or teams can maintain separate deduplication history.",
                    "default": "default",
                },
                "painTagFilter": {
                    "type": "string",
                    "enum": [
                        "any",
                        "crash_bug",
                        "billing_subscription",
                        "login_auth",
                        "performance_lag",
                        "ads_spam",
                        "missing_feature",
                        "customer_support",
                    ],
                    "description": "Optional deterministic multilingual pain-point filter (zero LLM surcharge).",
                    "default": "any",
                },
                "keyword": {
                    "type": "string",
                    "description": "Optional case-insensitive substring filter applied across review title and text (e.g. 'crash', 'refund', 'update').",
                    "default": "",
                },
                "includeAppDetails": {
                    "type": "boolean",
                    "description": "Fetches public app metadata via Google Play details page / Apple iTunes Lookup API before collecting reviews.",
                    "default": True,
                },
            },
        },
    },
    {
        "name": "monitor_youtube_channels_comments",
        "description": (
            "Fast 256 MB pure-HTTP YouTube Innertube monitor for public channel uploads and Newest-sorted comments "
            "(zero headless browser, zero YouTube API quota). Supports @handles, UC... IDs, channel URLs, direct video URLs, "
            "and mixed startUrls — enriched with zero-LLM deterministic signal tagging (buyer_intent, pain_point, "
            "feature_request, question) + 0-100 urgencyScore and Named KVS incremental deduplication "
            "(onlyNewVideos / onlyNewComments). Standard extraction $0.80->$0.45/1K; incremental monitoring $1.50->$0.90/1K (+$0.002 start; Free tier capped at 2 channels / 20 videos / 30 comments)."
        ),
        "annotations": {
            "title": "Monitor YouTube Channels & Newest Comments (Buyer-Intent & Pain Radar)",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "channels": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "One or more public YouTube channels as @handles (e.g. '@GoogleDevelopers'), channel IDs ('UC_x5XG1OV2P6uZZ5FSM9Ttw'), or channel URLs ('https://www.youtube.com/@GoogleDevelopers'). When all targets are empty, automatically falls back to @GoogleDevelopers (10 latest videos).",
                    "default": [],
                },
                "videoUrls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional direct YouTube video URLs (watch?v=, youtu.be/, shorts/, live/) or 11-character video IDs to extract Newest/Top comments directly without listing a channel first.",
                    "default": [],
                },
                "startUrls": {
                    "type": "array",
                    "items": {
                        "anyOf": [
                            {"type": "string"},
                            {"type": "object", "properties": {"url": {"type": "string"}}},
                        ]
                    },
                    "description": "Optional Apify RequestList-style URLs (channel URLs or video URLs). Automatically routed to channel video listing or direct comment extraction.",
                    "default": [],
                },
                "maxVideosPerChannel": {
                    "type": "integer",
                    "description": "Maximum number of latest public videos to fetch per channel (paginates automatically via Innertube continuation tokens). Free Apify tier is capped at 20 videos total per run.",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 20,
                },
                "includeComments": {
                    "type": "boolean",
                    "description": "When enabled, also fetches public comments for the latest videos discovered from each channel (up to maxVideosWithComments per channel). Direct videoUrls always fetch comments.",
                    "default": False,
                },
                "maxVideosWithComments": {
                    "type": "integer",
                    "description": "Limits how many of the latest videos per channel will have their comments extracted when includeComments is true (keeps runs fast and cost-predictable).",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 3,
                },
                "maxCommentsPerVideo": {
                    "type": "integer",
                    "description": "Maximum top-level comments to extract per video (paginates via Innertube continuation tokens). Free Apify tier is capped at 30 comments total per run.",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 40,
                },
                "commentSort": {
                    "type": "string",
                    "enum": ["newest", "top"],
                    "description": "Sort order read dynamically from YouTube sortFilterSubMenuRenderer. Use 'newest' for real-time buyer-intent and pain-point monitoring, or 'top' for highest-engagement comments.",
                    "default": "newest",
                },
                "signalFilter": {
                    "type": "string",
                    "enum": ["all", "any_signal", "buyer_intent", "pain_point", "feature_request", "question"],
                    "description": "Optionally emit only comments matching a specific zero-LLM deterministic signal tag (buyer_intent, pain_point, feature_request, question, or any_signal).",
                    "default": "all",
                },
                "minUrgencyScore": {
                    "type": "integer",
                    "description": "Filter emitted comments to those with urgencyScore >= threshold (0 returns all comments; 45+ surfaces high-intent leads and acute pain points).",
                    "minimum": 0,
                    "maximum": 100,
                    "default": 0,
                },
                "onlyNewVideos": {
                    "type": "boolean",
                    "description": "Persist seen videoIds in Apify Named Key-Value Store across scheduled runs and emit only newly published videos (billed as monitored-item).",
                    "default": False,
                },
                "onlyNewComments": {
                    "type": "boolean",
                    "description": "Persist seen commentIds in Apify Named Key-Value Store across scheduled runs and emit only freshly posted comments (billed as monitored-item).",
                    "default": False,
                },
                "stateKey": {
                    "type": "string",
                    "description": "Unique monitor key inside the Named Key-Value Store for isolating deduplication state across different competitor campaigns or clients.",
                    "default": "default",
                },
                "stateStoreName": {
                    "type": "string",
                    "description": "Apify Named Key-Value Store used to persist seen videoIds and commentIds across runs.",
                    "default": "youtube-monitor-state",
                },
                "maxTotalBytes": {
                    "type": "integer",
                    "description": "Hard per-run wire bandwidth cap in bytes (default 16 MB) to guarantee predictable, ultra-low proxy and compute cost.",
                    "minimum": 65536,
                    "maximum": 104857600,
                    "default": 16777216,
                },
                "proxyConfiguration": {
                    "type": "object",
                    "description": "Optional Apify Proxy settings (e.g. Residential) for high-volume cloud workloads. Direct HTTP runs first with zero proxy overhead when disabled.",
                    "default": {"useApifyProxy": False},
                },
            },
        },
    },
]

# 内置九大高价值 GTM 与竞品监控工作流提示词模板（覆盖全部 9 艘云端引擎与核心 Public Task 场景）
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
        "description": "Build a targeted list of high-spend ecommerce stores across 68,100+ active storefronts that use Klaviyo but lack a specific ad pixel.",
        "arguments": [
            {"name": "niche", "description": "Store niche keyword (e.g. 'skincare', 'coffee')", "required": True},
            {"name": "missing_tech", "description": "Missing pixel or app (e.g. 'TikTok Pixel')", "required": False},
        ],
    },
    {
        "name": "fortune500-workday-hiring-radar",
        "description": "Track fresh AI, engineering, or GTM roles across 1,514+ Fortune 500 Workday portals with disclosed salaries and tech stack signals.",
        "arguments": [
            {"name": "role_keyword", "description": "Target role or skill (e.g. 'Machine Learning', 'RevOps')", "required": True},
            {"name": "companies", "description": "Optional comma-separated company names/domains (e.g. 'NVIDIA,Salesforce,Adobe')", "required": False},
        ],
    },
    {
        "name": "multi-ats-ai-hiring-signals",
        "description": "Scan 4,060+ verified employers across 7 ATS platforms for fresh hiring velocity and B2B software buying intent.",
        "arguments": [
            {"name": "query", "description": "Role or B2B software signal (e.g. 'AI Engineer', 'Snowflake', 'HubSpot')", "required": True},
            {"name": "days", "description": "Lookback window in days (default: 7)", "required": False},
        ],
    },
    {
        "name": "sec-form-d-funding-radar",
        "description": "Discover newly funded US operating startups ($1M-$50M) from live SEC Form D XML filings with executives & optional website/email enrichment, OR fetch 10-K/10-Q/8-K/S-1 filings & XBRL financials for public tickers.",
        "arguments": [
            {
                "name": "mode",
                "description": "Extraction mode: 'form_d_leads' (default) or 'company_filings'",
                "required": False,
            },
            {
                "name": "query_or_tickers",
                "description": "Sector keyword for Form D (e.g. 'AI', 'Biotech') OR comma-separated tickers for company_filings (e.g. 'NVDA,AAPL,MSFT')",
                "required": False,
            },
            {
                "name": "min_offering_usd",
                "description": "Minimum Form D offering amount in USD (default: 1000000)",
                "required": False,
            },
        ],
    },
    {
        "name": "yc-hiring-startups-outbound",
        "description": "Filter actively hiring Y Combinator startups by recent batches, industry/tags, team size, and region with live public business email, social, and ATS board enrichment.",
        "arguments": [
            {
                "name": "batches",
                "description": "Comma-separated YC batch codes (e.g. 'W27,F26,S26,W26', default: 'F26,S26,W26')",
                "required": False,
            },
            {
                "name": "query",
                "description": "Optional keyword or sector focus (e.g. 'AI', 'Developer Tools', 'Fintech')",
                "required": False,
            },
            {
                "name": "region",
                "description": "Optional region filter (e.g. 'United States', 'Europe', 'Remote')",
                "required": False,
            },
        ],
    },
    {
        "name": "audit_competitor_google_ads",
        "description": "Audit newly launched Google Search, Display, and YouTube ads for one or more competitor domains with optional EU DSA impression ranges and direct 64KB landing-page UTM/pixel enrichment.",
        "arguments": [
            {
                "name": "domains",
                "description": "Comma-separated competitor domains (e.g. 'shopify.com,nike.com')",
                "required": True,
            },
            {
                "name": "region",
                "description": "Two-letter region code or 'ALL' (default: 'US'; EU codes like 'DE'/'FR' expose DSA metrics)",
                "required": False,
            },
            {
                "name": "enrich_landing_pages",
                "description": "Set 'true' to run direct 64KB landing-page UTM & pixel audit (default: 'false')",
                "required": False,
            },
        ],
    },
    {
        "name": "triage_app_store_churn_reviews",
        "description": "Triage fresh 1-3 star reviews across Google Play and Apple App Store, group complaints by multilingual painTags, and flag version crash regressions.",
        "arguments": [
            {
                "name": "apps",
                "description": "Comma-separated Google Play package names, Apple numeric IDs, or store URLs (e.g. 'com.spotify.music,324684580')",
                "required": True,
            },
            {
                "name": "country",
                "description": "Two-letter ISO storefront country code (default: 'us')",
                "required": False,
            },
            {
                "name": "pain_tag",
                "description": "Optional pain tag focus (e.g. 'any', 'crash_bug', 'billing_subscription'; default: 'any')",
                "required": False,
            },
        ],
    },
    {
        "name": "hunt_youtube_buyer_intent_leads",
        "description": "Scan newest YouTube comments across target creator or competitor channels to surface high-urgency buyer_intent leads (pricing, links, alternatives) and acute pain_point opportunities with Named KVS onlyNewComments deduplication.",
        "arguments": [
            {
                "name": "channels",
                "description": "Comma-separated YouTube @handles, UC... channel IDs, or channel URLs (e.g. '@GoogleDevelopers,@OpenAI')",
                "required": True,
            },
            {
                "name": "signal_filter",
                "description": "Signal focus: 'buyer_intent' (default), 'pain_point', 'any_signal', 'feature_request', 'question', or 'all'",
                "required": False,
            },
            {
                "name": "min_urgency_score",
                "description": "Minimum deterministic urgencyScore 0-100 (default: 45 for buyer_intent, 35 for pain_point)",
                "required": False,
            },
        ],
    },
]

# 暴露给 MCP 客户端的自省资源目录（含完整 9 舰概览与 26 个 Public Task 预设模板）
RESOURCES_SPEC: list[dict[str, Any]] = [
    {
        "uri": "noctua://catalog/overview",
        "name": "Noctua Data B2B Actor Suite Overview (v2.4 — 9 Engines)",
        "description": "Capabilities, built-in index coverage, pricing tiers, ecosystem links, and Public Task landing pages for all 9 Noctua Data MCP tools.",
        "mimeType": "application/json",
    },
    {
        "uri": "noctua://catalog/public-tasks",
        "name": "Noctua Data 26 Pre-Configured Public Task Templates",
        "description": "Ready-to-run Apify Public Task IDs across all 9 Noctua engines (14 legacy GTM presets + 8 Google Ads & Dual App Store presets + 4 YouTube Channel & Comments presets), Store landing URLs, sync API endpoints, and recommended JSON payloads.",
        "mimeType": "application/json",
    },
]


def _build_overview_catalog() -> dict[str, Any]:
    """构造 `noctua://catalog/overview` 资源的结构化 JSON 概览（含九舰能力与生态互链）。"""
    return {
        "provider": "Noctua Data",
        "serverVersion": SERVER_VERSION,
        "profileUrl": ECOSYSTEM_LINKS["apifyProfile"],
        "repositoryUrl": ECOSYSTEM_LINKS["mcpRepository"],
        "ecosystemLinks": ECOSYSTEM_LINKS,
        "tools": [
            {
                "tool": "search_ats_jobs",
                "actor": "kkhome/unified-ats-jobs",
                "coverage": "4,060+ verified employers, 780K+ active jobs across 7 ATS platforms",
                "pricingUsdPer1K": 1.50,
                "publicTaskUrl": _TOOL_TO_TASK["search_ats_jobs"]["taskUrl"],
            },
            {
                "tool": "discover_ecommerce_store_leads",
                "actor": "kkhome/store-tech-leads",
                "coverage": "68,100+ active verified Shopify (53,259) & WooCommerce (14,854) stores + live web long-tail discovery & 85+ SaaS apps",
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
                "coverage": "1,514+ verified Fortune 500 & tech Workday portals (550K+ active jobs) via pure CXS JSON API",
                "pricingUsdPer1K": 1.00,
                "publicTaskUrl": _TOOL_TO_TASK["search_workday_jobs"]["taskUrl"],
            },
            {
                "tool": "search_sec_edgar_funding",
                "actor": "kkhome/sec-edgar-funding-leads",
                "coverage": "Live SEC EDGAR Form D private funding XML leads (with website/email enrichment) & public 10-K/10-Q/8-K/S-1 XBRL financials",
                "pricingUsdPer1K": 1.50,
                "publicTaskUrl": _TOOL_TO_TASK["search_sec_edgar_funding"]["taskUrl"],
            },
            {
                "tool": "search_yc_startups",
                "actor": "kkhome/yc-startup-founder-leads",
                "coverage": "6,400+ daily-synced Y Combinator startups with polite public website email, social, ATS board & tech stack enrichment",
                "pricingUsdPer1K": 2.00,
                "publicTaskUrl": _TOOL_TO_TASK["search_yc_startups"]["taskUrl"],
            },
            {
                "tool": "monitor_google_ads_transparency",
                "actor": "kkhome/google-ads-transparency-scraper",
                "coverage": "Pure-HTTP Google Ads Transparency Center creatives (Search TEXT, Display IMAGE, YouTube VIDEO), EU DSA impressions, cross-run onlyNewAds & 64KB landing-page UTM/pixel audit",
                "pricingUsdPer1K": 0.95,
                "publicTaskUrl": _TOOL_TO_TASK["monitor_google_ads_transparency"]["taskUrl"],
            },
            {
                "tool": "monitor_app_store_reviews",
                "actor": "kkhome/google-play-reviews-scraper",
                "coverage": "Dual-store Google Play & Apple App Store reviews via pure HTTP with 7 zero-LLM multilingual painTags, version crash regression summaries & cross-run onlyNewReviews",
                "pricingUsdPer1K": 0.30,
                "publicTaskUrl": _TOOL_TO_TASK["monitor_app_store_reviews"]["taskUrl"],
            },
            {
                "tool": "monitor_youtube_channels_comments",
                "actor": "kkhome/youtube-channel-comments-monitor",
                "coverage": "256 MB pure-HTTP YouTube Innertube monitor for public channel uploads & Newest-sorted comments with zero-LLM buyer_intent/pain_point urgencyScore (0-100) & Named KVS onlyNewVideos/onlyNewComments",
                "pricingUsdPer1K": 0.80,
                "publicTaskUrl": _TOOL_TO_TASK["monitor_youtube_channels_comments"]["taskUrl"],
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
                f"Use discover_ecommerce_store_leads across 68,100+ active storefronts with searchQuery='{niche}', "
                f"requiredTech='Klaviyo', missingTech='{missing}', minTechSpendUsd=80, onlyWithEmail=true, "
                f"and skipPreviousStores=true. Reference Public Task template: {task_url}"
            )
        elif p_name == "fortune500-workday-hiring-radar":
            role_kw = p_args.get("role_keyword", "Machine Learning")
            raw_cos = str(p_args.get("companies") or "").strip()
            cos_clause = (
                f"companies={[c.strip() for c in raw_cos.split(',') if c.strip()]}"
                if raw_cos
                else "companies=[] (scan across all 1,514+ indexed Fortune 500 Workday portals)"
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
        elif p_name == "sec-form-d-funding-radar":
            sec_mode = str(p_args.get("mode") or "form_d_leads").strip()
            raw_qt = str(p_args.get("query_or_tickers") or "").strip()
            if sec_mode == "company_filings":
                tickers = [t.strip() for t in raw_qt.split(",") if t.strip()] if raw_qt else ["NVDA", "AAPL", "MSFT"]
                task_url = _TASK_BY_ID["sp500-sec-10k-10q-xbrl-financials"]["taskUrl"]
                text = (
                    f"Use search_sec_edgar_funding with mode='company_filings', companies={tickers}, "
                    f"filingTypes=['10-K', '10-Q', '8-K', 'S-1'], daysBack=0, maxResults=25, and summarize "
                    f"latest filing URLs alongside normalized XBRL Revenue, Net Income, and Cash metrics. "
                    f"Reference Public Task template: {task_url}"
                )
            else:
                min_amt = p_args.get("min_offering_usd", 1000000)
                q_clause = f"searchQuery='{raw_qt}', " if raw_qt else ""
                task_url = _TASK_BY_ID["newly-funded-us-startups-form-d-1m-50m"]["taskUrl"]
                text = (
                    f"Use search_sec_edgar_funding with mode='form_d_leads', {q_clause}daysBack=0, "
                    f"minOfferingAmount={min_amt}, maxOfferingAmount=50000000, excludePooledFunds=true, "
                    f"enrichCompanyWebsite=true, maxResults=25, and output a structured outbound table of "
                    f"funded startups, offering amounts, executives, websites, and contact emails. "
                    f"Reference Public Task template: {task_url}"
                )
        elif p_name == "yc-hiring-startups-outbound":
            raw_batches = str(p_args.get("batches") or "F26,S26,W26").strip()
            batch_list = [b.strip() for b in raw_batches.split(",") if b.strip()]
            q_val = str(p_args.get("query") or "").strip()
            reg_val = str(p_args.get("region") or "").strip()
            extra_parts = []
            if q_val:
                extra_parts.append(f"searchQuery='{q_val}'")
            if reg_val:
                extra_parts.append(f"regions={[reg_val]}")
            extra_clause = (", " + ", ".join(extra_parts)) if extra_parts else ""
            task_url = _TOOL_TO_TASK["search_yc_startups"]["taskUrl"]
            text = (
                f"Use search_yc_startups with batches={batch_list}, status='Active', onlyHiring=true, "
                f"minTeamSize=5, enrichWebsiteAndContacts=true{extra_clause}, maxResults=25, and build an "
                f"outreach-ready summary with company one-liner, team size, verified business emails, "
                f"ATS hiring board URL, LinkedIn/GitHub, and detected B2B tech stack signals. "
                f"Reference Public Task template: {task_url}"
            )
        elif p_name == "audit_competitor_google_ads":
            raw_domains = str(p_args.get("domains") or "shopify.com").strip()
            domain_list = [d.strip() for d in raw_domains.split(",") if d.strip()] or ["shopify.com"]
            region = str(p_args.get("region") or "US").strip().upper()
            enrich_raw = str(p_args.get("enrich_landing_pages") or "false").strip().lower()
            enrich_flag = enrich_raw in ("1", "true", "yes", "on")
            eu_codes = {"DE", "FR", "NL", "ES", "IT", "BE", "SE", "PL", "AT", "IE"}
            include_details = region in eu_codes
            task_key = (
                "google-ads-landing-page-utm-audit"
                if enrich_flag
                else "google-ads-eu-dsa-monitor"
                if include_details
                else "google-ads-transparency-by-domain"
            )
            task_url = _TASK_BY_ID[task_key]["taskUrl"]
            text = (
                f"Use monitor_google_ads_transparency with domains={domain_list}, region='{region}', "
                f"format='ALL', onlyNewAds=true, includeCreativeDetails={str(include_details).lower()}, "
                f"enrichLandingPages={str(enrich_flag).lower()}, maxResults=50. Group results by advertiser "
                f"and creative format (TEXT/IMAGE/VIDEO), highlight newly launched creatives (isNewAd=true), "
                f"EU DSA impression ranges when available, and landing-page UTM/pixel tags. "
                f"Reference Public Task template: {task_url}"
            )
        elif p_name == "triage_app_store_churn_reviews":
            raw_apps = str(p_args.get("apps") or "com.spotify.music,324684580").strip()
            app_list = [a.strip() for a in raw_apps.split(",") if a.strip()] or ["com.spotify.music", "324684580"]
            country = str(p_args.get("country") or "us").strip().lower()
            pain_tag = str(p_args.get("pain_tag") or "any").strip().lower()
            task_key = (
                "app-version-crash-regression-monitor"
                if pain_tag == "crash_bug"
                else "ios-android-dual-store-pain-tracker"
                if len(app_list) > 1
                else "google-play-1-to-3-star-churn-monitor"
            )
            task_url = _TASK_BY_ID[task_key]["taskUrl"]
            text = (
                f"Use monitor_app_store_reviews with apps={app_list}, minStars=1, maxStars=3, sort='newest', "
                f"country='{country}', painTagFilter='{pain_tag}', onlyNewReviews=true, includeAppDetails=true, "
                f"maxReviews=100. Break down complaint volume across Google Play vs Apple App Store, rank top "
                f"painTags (crash_bug, billing_subscription, login_auth, performance_lag), and flag any appVersion "
                f"showing crash regression spikes with representative user quotes. "
                f"Reference Public Task template: {task_url}"
            )
        elif p_name == "hunt_youtube_buyer_intent_leads":
            raw_channels = str(p_args.get("channels") or "@GoogleDevelopers").strip()
            channel_list = [c.strip() for c in raw_channels.split(",") if c.strip()] or ["@GoogleDevelopers"]
            sig_filter = str(p_args.get("signal_filter") or "buyer_intent").strip().lower()
            valid_yt_signals = {"all", "any_signal", "buyer_intent", "pain_point", "feature_request", "question"}
            if sig_filter not in valid_yt_signals:
                sig_filter = "buyer_intent"
            default_urgency = 35 if sig_filter == "pain_point" else 0 if sig_filter == "all" else 45
            raw_urgency = p_args.get("min_urgency_score")
            try:
                min_urgency = max(0, min(int(raw_urgency), 100)) if raw_urgency not in (None, "") else default_urgency
            except (TypeError, ValueError):
                min_urgency = default_urgency
            task_key = (
                "youtube-competitor-pain-monitor"
                if sig_filter == "pain_point"
                else "youtube-comments-newest-scraper"
                if sig_filter == "all"
                else "youtube-buyer-intent-lead-radar"
            )
            task_url = _TASK_BY_ID[task_key]["taskUrl"]
            text = (
                f"Use monitor_youtube_channels_comments with channels={channel_list}, maxVideosPerChannel=10, "
                f"includeComments=true, maxVideosWithComments=3, maxCommentsPerVideo=80, commentSort='newest', "
                f"signalFilter='{sig_filter}', minUrgencyScore={min_urgency}, onlyNewVideos=true, "
                f"onlyNewComments=true, stateKey='youtube-buyer-intent-radar'. Rank the resulting leads by "
                f"urgencyScore descending, separate high-intent buyer_intent comments (pricing, purchase links, "
                f"alternatives) from acute competitor pain_point complaints, include author, videoUrl, "
                f"matchedKeywords, and draft concise non-spammy outreach angles. "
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
                "totalCount": len(PUBLIC_TASKS_SPEC),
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
