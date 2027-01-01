# Noctua B2B Data & GTM MCP Server (v2.4)

[![noctua-b2b-mcp MCP server](https://glama.ai/mcp/servers/kkhomej33-netizen/noctua-b2b-mcp/badges/score.svg)](https://glama.ai/mcp/servers/kkhomej33-netizen/noctua-b2b-mcp)
[![Official MCP Registry](https://img.shields.io/badge/MCP%20Registry-10%20Remote%20Servers-1f6feb)](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.kkhomej33-netizen)
[![M8ven Score](https://m8ven.ai/badge/mcp/kkhomej33-netizen-noctua-b2b-mcp-102vhh?v=f165697ca7aa681d53beed96cf5bb98b)](https://m8ven.ai/mcp/kkhomej33-netizen-noctua-b2b-mcp-102vhh?s=readme)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-2ea44f)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<!-- APIFY_AFFILIATE_ANCHOR: append ?fpr=YOUR_ID to Apify links once Wise affiliate is active -->

Official zero-dependency Model Context Protocol (MCP) server for **[Noctua Data](https://apify.com/kkhome)** — exposing **9 lightweight, browserless B2B intelligence & competitive monitoring engines**, **9 GTM/monitoring workflow prompts**, **26 pre-configured Public Task presets**, and **5 ready-to-run starter templates** for **Claude Desktop**, **Claude Code**, **Cursor**, **VS Code**, **Antigravity**, **OpenAI Agents**, **LangChain**, **Glama**, **Clay**, and **n8n** workflows.

All cloud extraction engines execute on minimal **256 MB** serverless containers via official public APIs and clean SSR/RPC parsing, keeping platform compute overhead near **$0.00** with built-in cross-run deduplication.

---

## Official MCP Registry (Zero-Install Remote Streamable HTTP)

Prefer zero local installation? All **10** distinct remote MCP servers are published and active on the **[Official Model Context Protocol Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.kkhomej33-netizen)** (pass your Apify API token via `Authorization: Bearer <APIFY_TOKEN>`):

| Official Registry ID | Streamable HTTP Endpoint | Manifest |
| :--- | :--- | :--- |
| `io.github.kkhomej33-netizen/google-ads-transparency-mcp` | `https://kkhome--google-ads-transparency-scraper.apify.actor/mcp` | [`server.json`](registry/google-ads-transparency/server.json) |
| `io.github.kkhomej33-netizen/app-store-reviews-mcp` | `https://kkhome--google-play-reviews-scraper.apify.actor/mcp` | [`server.json`](registry/app-store-reviews/server.json) |
| `io.github.kkhomej33-netizen/youtube-channel-comments-mcp` | `https://kkhome--youtube-channel-comments-monitor.apify.actor/mcp` | [`server.json`](registry/youtube-channel-comments/server.json) |
| `io.github.kkhomej33-netizen/ecommerce-store-leads-mcp` | `https://kkhome--store-tech-leads.apify.actor/mcp` | [`server.json`](registry/ecommerce-store-leads/server.json) |
| `io.github.kkhomej33-netizen/marketplace-app-reviews-mcp` | `https://kkhome--shopify-chrome-app-reviews.apify.actor/mcp` | [`server.json`](registry/marketplace-app-reviews/server.json) |
| `io.github.kkhomej33-netizen/unified-ats-jobs-mcp` | `https://kkhome--unified-ats-jobs.apify.actor/mcp` | [`server.json`](registry/unified-ats-jobs/server.json) |
| `io.github.kkhomej33-netizen/workday-jobs-mcp` | `https://kkhome--workday-jobs-scraper.apify.actor/mcp` | [`server.json`](registry/workday-jobs/server.json) |
| `io.github.kkhomej33-netizen/sec-edgar-funding-mcp` | `https://kkhome--sec-edgar-funding-leads.apify.actor/mcp` | [`server.json`](registry/sec-edgar-funding/server.json) |
| `io.github.kkhomej33-netizen/yc-startup-leads-mcp` | `https://kkhome--yc-startup-founder-leads.apify.actor/mcp` | [`server.json`](registry/yc-startup-leads/server.json) |
| `io.github.kkhomej33-netizen/noctua-b2b-intelligence-mcp` | `https://mcp.apify.com/?tools=kkhome/store-tech-leads,kkhome/shopify-chrome-app-reviews,kkhome/unified-ats-jobs,kkhome/workday-jobs-scraper,kkhome/sec-edgar-funding-leads,kkhome/yc-startup-founder-leads` | [`server.json`](registry/noctua-b2b-intelligence/server.json) |

---

## Quickstart Templates (Claude Code, Cursor, n8n, OpenAI Agents & LangChain)

Prefer a point-and-click config builder? Generate customized Claude Code, Cursor, VS Code, and Claude Desktop snippets locally in your browser (zero telemetry, zero secret upload) with the **[Interactive MCP Config Generator](https://kkhomej33-netizen.github.io/noctua-open-index/tools/mcp-config-generator.html)** (`noctua-open-index/tools/mcp-config-generator.html`), or copy-paste any of the **5 verified starter templates** in [`examples/`](examples/):

| Framework / Client | Ready-to-Run Starter | Coverage & Verification Command |
| :--- | :--- | :--- |
| **Claude Code CLI** | [`examples/claude_code_setup.sh`](examples/claude_code_setup.sh) | One-command setup registering all **10** Official MCP Registry Streamable HTTP servers via `$APIFY_TOKEN` (`bash examples/claude_code_setup.sh --dry-run`) |
| **Cursor & VS Code** | [`examples/cursor_vscode_mcp.json`](examples/cursor_vscode_mcp.json) | Drop-in `.cursor/mcp.json` / `.vscode/mcp.json` config covering all **10** remote Streamable HTTP servers with `${env:APIFY_TOKEN}` |
| **OpenAI Agents SDK & Raw HTTP** | [`examples/openai_agents_mcp_demo.py`](examples/openai_agents_mcp_demo.py) | Zero-heavy-dep dual-mode client (raw Streamable HTTP JSON-RPC 2.0 + `MCPServerStreamableHttp`) across `google-ads-transparency-mcp`, `ecommerce-store-leads-mcp`, `sec-edgar-funding-mcp` & `yc-startup-leads-mcp` (`python3 examples/openai_agents_mcp_demo.py --offline-demo`) |
| **n8n Automation** | [`examples/n8n_competitor_radar_workflow.json`](examples/n8n_competitor_radar_workflow.json) | Importable daily competitor radar calling `google-ads-transparency-scraper`, `google-play-reviews-scraper` & `youtube-channel-comments-monitor` in parallel -> high-risk scoring -> Slack & Feishu webhooks |
| **LangChain / LangGraph** | [`examples/langchain_mcp_quickstart.py`](examples/langchain_mcp_quickstart.py) | Clean `langchain-mcp-adapters` (`MultiServerMCPClient`) quickstart wired to all **10** remote Streamable HTTP endpoints (`python3 examples/langchain_mcp_quickstart.py --print-config`) |

### Copy-Paste Quick Commands

```sh
# 1) Grab your free Apify API token ($5/month free credit): https://console.apify.com/settings/integrations
export APIFY_TOKEN="your_apify_token"

# 2) Claude Code — preview or register all 10 remote MCP servers
bash examples/claude_code_setup.sh --list
bash examples/claude_code_setup.sh --dry-run
bash examples/claude_code_setup.sh

# 3) Cursor / VS Code — copy into your workspace config
cp examples/cursor_vscode_mcp.json .cursor/mcp.json   # or .vscode/mcp.json

# 4) OpenAI Agents / Raw Streamable HTTP — verify offline or call live
python3 examples/openai_agents_mcp_demo.py --offline-demo
python3 examples/openai_agents_mcp_demo.py --mode http

# 5) LangChain (langchain-mcp-adapters) — inspect config offline or run live agent
python3 examples/langchain_mcp_quickstart.py --print-config
python3 examples/langchain_mcp_quickstart.py --preset competitive
```

---

## Exposed MCP Tools (v2.4 — 9 Live B2B & Competitive Monitoring Engines)

| MCP Tool | Underlying Cloud Engine | Built-In Verified Coverage | All-Inclusive PPE Rate |
| :--- | :--- | :--- | :--- |
| **`monitor_youtube_channels_comments`** *(New in v2.3)* | [`kkhome/youtube-channel-comments-monitor`](https://apify.com/kkhome/youtube-channel-comments-monitor) | **256 MB Pure-HTTP YouTube Innertube Engine**: monitors public channel uploads & auto-switches to `Newest`-sorted comments (`@handle`, `UC...` ID, channel/video URLs, `startUrls`) with zero-LLM deterministic `buyer_intent` / `pain_point` / `feature_request` / `question` tagging, `0–100` `urgencyScore` & Named KVS `onlyNewVideos`/`onlyNewComments` deduplication *(Free tier capped at 2 channels / 20 videos / 30 comments)* | **$0.80 -> $0.45 / 1K** videos/comments; **$1.50 -> $0.90 / 1K** monitored (`+$0.002` start) |
| **`monitor_google_ads_transparency`** *(New in v2.2)* | [`kkhome/google-ads-transparency-scraper`](https://apify.com/kkhome/google-ads-transparency-scraper) | **Pure-HTTP Google Ads Transparency Center**: Search `TEXT`, Display `IMAGE`, and YouTube `VIDEO` ads by domain, batch domains, advertiser name, or `AR...` IDs across global + 27 EU DSA regions — with cross-run `onlyNewAds` KVS deduplication, EU DSA impression ranges & optional 64KB direct landing-page UTM/pixel audit | **$0.95 -> $0.65 / 1,000 ads** (`+$0.002` start, optional `+$0.001` landing) |
| **`monitor_app_store_reviews`** *(New in v2.2)* | [`kkhome/google-play-reviews-scraper`](https://apify.com/kkhome/google-play-reviews-scraper) | **Dual-Store Google Play & Apple App Store Engine**: auto-detects Android package names, Apple numeric IDs, and store URLs into one unified schema with 7 zero-LLM multilingual `painTags`, version crash regression tracking & cross-run `onlyNewReviews` deduplication | **$0.30 / 1,000 reviews** (`+$0.003` start, `+$0.002` app detail) |
| **`discover_ecommerce_store_leads`** *(Upgraded v2.0)* | [`kkhome/store-tech-leads`](https://apify.com/kkhome/store-tech-leads) | **68,100+ Active Stores** (`53,259` Shopify + `14,854` custom-domain WooCommerce) + live web niche search, Web Pixels 2.0 sandbox decoding, verified emails (incl. Cloudflare decode), 85+ SaaS apps, `isShopifyPlus` & monthly SaaS tech spend (`$/mo`) | **$2.00 / 1,000 stores** |
| **`search_sec_edgar_funding`** *(New in v2.1)* | [`kkhome/sec-edgar-funding-leads`](https://apify.com/kkhome/sec-edgar-funding-leads) | **Dual-Mode Official SEC EDGAR Engine**: (`form_d_leads`) newly funded US startups from live SEC Form D XML with offering amounts, executives, 506(b)/506(c), operating-startup filter & polite website/email enrichment; (`company_filings`) `10-K`, `10-Q`, `8-K`, `S-1` filings + normalized XBRL Revenue, Net Income & Cash | **$1.50 / 1,000 filings** |
| **`search_yc_startups`** *(New in v2.1)* | [`kkhome/yc-startup-founder-leads`](https://apify.com/kkhome/yc-startup-founder-leads) | **6,400+ Daily-Synced Y Combinator Startups** filterable by batch (`W27`, `F26`, `S26`, `W26`), industry, tags, hiring status, Top Companies, team size & region + built-in polite HTTP enrichment for verified public business emails, LinkedIn/X/GitHub, ATS hiring boards (Ashby/Greenhouse/Lever/Workable/Workday) & 35+ tech signals | **$2.00 / 1,000 companies** |
| **`search_workday_jobs`** | [`kkhome/workday-jobs-scraper`](https://apify.com/kkhome/workday-jobs-scraper) | **1,514+ Verified Fortune 500 & Tech Workday Portals** (~554,000 live jobs) via pure Workday CXS JSON API — pass company names/aliases (`NVIDIA`, `Adobe`, `RTX`, `Walmart`), bare domains (`salesforce.com`), Workday URLs, or leave blank to search all portals + normalized Pay Transparency salaries & 95+ B2B tech signals | **$1.00 / 1,000 jobs** |
| **`extract_app_reviews_and_churn_leads`** | [`kkhome/shopify-chrome-app-reviews`](https://apify.com/kkhome/shopify-chrome-app-reviews) | **3-in-1 Marketplaces** (`Shopify App Store`, `Chrome Web Store`, `WordPress.org`) + whole category benchmarks, `Built for Shopify` badges, Chrome manifest permissions, 8 pain/churn tags & live Shopify reviewer -> merchant domain/email resolution | **$1.00 / 1,000 items** |
| **`search_ats_jobs`** | [`kkhome/unified-ats-jobs`](https://apify.com/kkhome/unified-ats-jobs) | **4,060+ Employers** (~780,700 active jobs across `Workday`, `Greenhouse`, `Ashby`, `Lever`, `SmartRecruiters`, `Recruitee`, `Workable`) + bare domain auto-resolution, `postedWithinDays`, normalized salaries & 95+ B2B tech signals | **$1.50 / 1,000 jobs** |

---

## 26 Pre-Configured One-Click Public Tasks (All Live on Apify Store)

Test live sample output in one click in your browser or trigger directly via MCP Prompts (`prompts/list`) & MCP Resources (`noctua://catalog/public-tasks` / [`mcp/public_tasks.json`](mcp/public_tasks.json)):

### New YouTube Channel & Newest Comments Buyer-Intent Radar (4 Public Tasks — v2.3)

| Public Task Preset | MCP Tool | Task ID | One-Click Store Landing Page |
| :--- | :--- | :--- | :--- |
| **YouTube Channel New Videos Monitor (Incremental `onlyNewVideos`)** | `monitor_youtube_channels_comments` | `W9xxF2J1ayrCVdPX2` | [Run Public Task](https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-channel-videos-monitor) |
| **YouTube Comments Scraper — Newest First (256MB, from $0.45/1K)** | `monitor_youtube_channels_comments` | `v3ZA54eDdb7UfzigW` | [Run Public Task](https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-comments-newest-scraper) |
| **YouTube Buyer-Intent Comment Lead Radar (Zero-LLM Scoring)** | `monitor_youtube_channels_comments` | `RZbK8avvX4ZflSmh4` | [Run Public Task](https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-buyer-intent-lead-radar) |
| **YouTube Competitor Channel & Pain-Point Alert Monitor** | `monitor_youtube_channels_comments` | `oU4oy8baCYaGz1zML` | [Run Public Task](https://apify.com/kkhome/youtube-channel-comments-monitor/examples/youtube-competitor-pain-monitor) |

### Competitive Ads & Mobile App Reviews Landing Pages (8 Public Tasks — v2.2)

| Public Task Preset | MCP Tool | Task ID | One-Click Store Landing Page |
| :--- | :--- | :--- | :--- |
| **Google Ads Transparency Creatives by Domain (Search, Display & Video)** | `monitor_google_ads_transparency` | `LJrK34ihSRP4vanee` | [Run Public Task](https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-transparency-by-domain) |
| **Google & YouTube Competitor Video Ads Tracker** | `monitor_google_ads_transparency` | `M5W1Yqc1eBkfUCd0E` | [Run Public Task](https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-competitor-video-ads) |
| **EU DSA Google Ads Impression Ranges & Compliance Monitor** | `monitor_google_ads_transparency` | `03KG4lhBHjAr6US9l` | [Run Public Task](https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-eu-dsa-monitor) |
| **Google Ads Landing-Page UTM & Ad Pixel Audit (Direct 64KB)** | `monitor_google_ads_transparency` | `fPE2gZDREhTiUbjEw` | [Run Public Task](https://apify.com/kkhome/google-ads-transparency-scraper/examples/google-ads-landing-page-utm-audit) |
| **Google Play 1-3 Star Churn & Complaint Monitor** | `monitor_app_store_reviews` | `GsoQuPyvJzrVSVoDl` | [Run Public Task](https://apify.com/kkhome/google-play-reviews-scraper/examples/google-play-1-to-3-star-churn-monitor) |
| **Apple App Store Competitor Negative Reviews Extractor** | `monitor_app_store_reviews` | `JG6D9qG0VCrRzFr8k` | [Run Public Task](https://apify.com/kkhome/google-play-reviews-scraper/examples/apple-app-store-competitor-reviews) |
| **iOS & Android Dual-Store Unified Pain-Tag Tracker** | `monitor_app_store_reviews` | `mTlVacnNV8Uep6T9T` | [Run Public Task](https://apify.com/kkhome/google-play-reviews-scraper/examples/ios-android-dual-store-pain-tracker) |
| **Mobile App Version Crash Regression Monitor (1-2 Star)** | `monitor_app_store_reviews` | `Gb95CWE9iOrreyQwn` | [Run Public Task](https://apify.com/kkhome/google-play-reviews-scraper/examples/app-version-crash-regression-monitor) |

### Core 4-Fleet Published Landing Pages (10 Public Tasks)

| Public Task Preset | MCP Tool | Task ID | One-Click Store Landing Page |
| :--- | :--- | :--- | :--- |
| **US Shopify & WooCommerce Stores Using Klaviyo (Verified Emails)** | `discover_ecommerce_store_leads` | `yxkgu8aDOlY6gXaKd` | [Run Public Task](https://apify.com/kkhome/store-tech-leads/examples/us-shopify-woocommerce-klaviyo-emails) |
| **WooCommerce Store Leads With Verified Emails & Tech Stack** | `discover_ecommerce_store_leads` | `wJvPMNDc8Ncijaaea` | [Run Public Task](https://apify.com/kkhome/store-tech-leads/examples/woocommerce-store-leads-verified-emails) |
| **US Shopify Plus Stores Missing TikTok Pixel (Ad Agency Leads)** | `discover_ecommerce_store_leads` | `CpUByk7LXEMkkZKy6` | [Run Public Task](https://apify.com/kkhome/store-tech-leads/examples/shopify-plus-missing-tiktok-pixel-leads) |
| **High-Spend Shopify Stores Using Gorgias ($150+/mo SaaS Tier)** | `discover_ecommerce_store_leads` | `WgYmzShX64H9SRVUw` | [Run Public Task](https://apify.com/kkhome/store-tech-leads/examples/shopify-high-spend-gorgias-recharge-leads) |
| **Workday AI & Engineering Jobs: NVIDIA, Salesforce, Adobe** | `search_workday_jobs` | `250LYC2dPGH4HBhzM` | [Run Public Task](https://apify.com/kkhome/workday-jobs-scraper/examples/fortune-500-workday-ai-engineering-jobs) |
| **US Workday Jobs Paying $150K+ With Full JDs & Tech Signals** | `search_workday_jobs` | `oHeedyzHB5gmFWMhK` | [Run Public Task](https://apify.com/kkhome/workday-jobs-scraper/examples/us-workday-jobs-150k-salary-filter) |
| **Klaviyo & Gorgias 1-3 Star Churn Leads & Shopify Store Emails** | `extract_app_reviews_and_churn_leads` | `lcfsQTh9dUzu2XxcJ` | [Run Public Task](https://apify.com/kkhome/shopify-chrome-app-reviews/examples/shopify-app-churn-leads-with-emails) |
| **Shopify App Store Category Benchmark & Built for Shopify Audit** | `extract_app_reviews_and_churn_leads` | `fhCl4KzD8v3z8lKDb` | [Run Public Task](https://apify.com/kkhome/shopify-chrome-app-reviews/examples/shopify-app-store-category-benchmark) |
| **AI & Engineering Hiring Signals: Workday, Ashby & Greenhouse** | `search_ats_jobs` | `sSygyUqBdXLqwc9sr` | [Run Public Task](https://apify.com/kkhome/unified-ats-jobs/examples/ai-engineering-hiring-signals-multi-ats) |
| **Greenhouse Jobs Batch API: Live Roles, Salaries & Tech** | `search_ats_jobs` | `kDsUzut8zpTpCwg8E` | [Run Public Task](https://apify.com/kkhome/unified-ats-jobs/examples/greenhouse-jobs-batch-api-tech-signals) |

### Fleet #5 & #6 Published Landing Pages (4 SEC EDGAR & Y Combinator Public Tasks)

| Public Task Preset | MCP Tool | Task ID | One-Click Store Landing Page |
| :--- | :--- | :--- | :--- |
| **Newly Funded US Startups ($1M-$50M SEC Form D + Emails)** | `search_sec_edgar_funding` | `8kvfgzYhll3hq45fk` | [Run Public Task](https://apify.com/kkhome/sec-edgar-funding-leads/examples/newly-funded-us-startups-form-d-1m-50m) |
| **NVIDIA, Apple & Microsoft 10-K/10-Q Filings & XBRL Metrics** | `search_sec_edgar_funding` | `wA35NC9DNszANfB0R` | [Run Public Task](https://apify.com/kkhome/sec-edgar-funding-leads/examples/sp500-sec-10k-10q-xbrl-financials) |
| **Latest YC Batch Startups Actively Hiring (Emails & ATS)** | `search_yc_startups` | `CMIO9N4LDO5y97JWn` | [Run Public Task](https://apify.com/kkhome/yc-startup-founder-leads/examples/yc-latest-batches-hiring-startups-emails) |
| **US Y Combinator AI Startups With Verified Emails & Tech** | `search_yc_startups` | `qsdg44hytsyiAQbHu` | [Run Public Task](https://apify.com/kkhome/yc-startup-founder-leads/examples/us-yc-ai-startups-verified-emails-tech) |

---

## Quickstart Configuration (`Claude Desktop` / `Cursor` / `Antigravity`)

Get a free API token (includes **$5/month free Apify credit**) from [Apify Console -> Integrations](https://console.apify.com/settings/integrations), then pick your preferred runtime:

### Option A: Local Docker MCP Server (Non-Root, Zero External Deps)

```sh
git clone https://github.com/kkhomej33-netizen/noctua-b2b-mcp.git
cd noctua-b2b-mcp
docker build -t noctua-b2b-mcp .
```

Add this to your MCP client config:

```json
{
  "mcpServers": {
    "noctua-b2b-mcp": {
      "command": "docker",
      "args": [
        "run",
        "-i",
        "--rm",
        "-e",
        "APIFY_TOKEN",
        "noctua-b2b-mcp"
      ],
      "env": {
        "APIFY_TOKEN": "<YOUR_APIFY_TOKEN>"
      }
    }
  }
}
```

### Option B: Direct Python `stdio` Server (No Docker Needed)

```json
{
  "mcpServers": {
    "noctua-b2b-mcp": {
      "command": "python3",
      "args": ["/path/to/noctua-b2b-mcp/server.py"],
      "env": {
        "APIFY_TOKEN": "<YOUR_APIFY_TOKEN>"
      }
    }
  }
}
```

### Option C: Zero-Install Hosted Bridge (`npx`)

See [`mcp/claude_desktop_config.json`](mcp/claude_desktop_config.json):

```json
{
  "mcpServers": {
    "noctua-b2b-intelligence": {
      "command": "npx",
      "args": [
        "-y",
        "@apify/actors-mcp-server",
        "--actors",
        "kkhome/unified-ats-jobs,kkhome/store-tech-leads,kkhome/shopify-chrome-app-reviews,kkhome/workday-jobs-scraper,kkhome/sec-edgar-funding-leads,kkhome/yc-startup-founder-leads,kkhome/google-ads-transparency-scraper,kkhome/google-play-reviews-scraper,kkhome/youtube-channel-comments-monitor"
      ],
      "env": {
        "APIFY_TOKEN": "<YOUR_APIFY_TOKEN>"
      }
    }
  }
}
```

---

## Noctua Open-Source Ecosystem & Free Live Benchmarks

Pair this MCP server with our free live benchmark portal, zero-dependency local CLI, and ready-to-import GTM automation workflows:

- **Free Live Open Commerce & Hiring Data Index**: [Noctua Open Index (`noctua-open-index`)](https://kkhomej33-netizen.github.io/noctua-open-index/) — real-time interactive benchmarks across **68,113 active Shopify & WooCommerce storefronts** and **4,064+ ATS employers / 780K+ jobs** (plus machine-readable `llms.txt` for AI agents).
- **Zero-Dependency Open-Source CLI (`noctua-ecom-cli`)**: [github.com/kkhomej33-netizen/noctua-ecom-cli](https://github.com/kkhomej33-netizen/noctua-ecom-cli) — inspect any Shopify or WooCommerce store's tech stack, Web Pixels 2.0, monthly SaaS spend, and contact emails locally for **$0 without an API token** (`ecom-tech inspect beardbrand.com --json`), complete with an Agent `SKILL.md`.
- **Production n8n & Make.com GTM Blueprints**: [github.com/kkhomej33-netizen/noctua-automation-blueprints](https://github.com/kkhomej33-netizen/noctua-automation-blueprints) — copy-paste recurring Clay, n8n, and Make.com automation templates with cross-run deduplication built in.
- **Zero-Server MIT Daily Monitoring GitHub Actions**:
  - [`youtube-buyer-intent-alerts`](https://github.com/kkhomej33-netizen/youtube-buyer-intent-alerts) — daily YouTube `buyer_intent` & competitor `pain_point` comment alerts to Slack, Discord, Feishu, and DingTalk using `onlyNewVideos: true` + `onlyNewComments: true`.
  - [`google-ads-competitor-slack-alerts`](https://github.com/kkhomej33-netizen/google-ads-competitor-slack-alerts) — daily competitor Google Ads alerts to Slack, Discord, Feishu, and DingTalk using `onlyNewAds: true`.
  - [`app-store-churn-radar`](https://github.com/kkhomej33-netizen/app-store-churn-radar) — daily Android + iOS 1-3 star churn & version crash regression alerts to Slack, Discord, Feishu, and DingTalk using `onlyNewReviews: true`.

---

## Example Agent Prompts

- *"Monitor `@GoogleDevelopers` and `@OpenAI` on YouTube with `includeComments=true`, `commentSort='newest'`, `signalFilter='buyer_intent'`, `minUrgencyScore=45`, and `onlyNewComments=true` to rank ready-to-buy leads and competitor pain points."*
- *"Audit newly launched Google Search, Display, and YouTube ads for `shopify.com` and `nike.com` in the US with `onlyNewAds=true`, and run a 64KB direct landing-page UTM & pixel check on the text creatives."*
- *"Triage fresh 1-3 star reviews for `com.spotify.music` (Google Play) and `324684580` (Apple App Store), rank the top multilingual `painTags`, and flag any `appVersion` experiencing a `crash_bug` spike."*

- *"Pull newly funded US operating startups raising $1M-$50M from live SEC Form D filings (excluding pooled funds), enrich their public websites and contact emails, and rank by offering amount."*
- *"Fetch the latest 10-K, 10-Q, and 8-K SEC filings plus normalized XBRL Revenue, Net Income, and Cash metrics for NVDA, AAPL, and MSFT."*
- *"Find actively hiring Y Combinator startups from batches F26, S26, and W26 with at least 5 employees, enriched with verified business emails, Ashby/Greenhouse ATS URLs, and B2B tech stack signals."*
- *"Search Fortune 500 Workday portals (`NVIDIA`, `salesforce.com`, `Adobe`) for Machine Learning roles in the United States paying $150K+ with disclosed salaries and B2B tech stack tags."*
- *"Discover 20 US skincare Shopify stores across 68,100+ active storefronts spending at least $100/month on apps that use Klaviyo but are missing the TikTok Pixel, with verified contact emails and cross-run deduplication."*
- *"Pull the newest 1-star and 2-star reviews on Klaviyo and Gorgias from the Shopify App Store, tag billing complaints, and resolve the unhappy merchants' live store domains and emails."*
- *"Find US remote Account Executive roles posted in the last 7 days across all 7 ATS platforms at companies mentioning HubSpot or Snowflake, including company domains and normalized salaries."*

---

## Clay / n8n / Make HTTP API Endpoints

- **YouTube Channel & Comments Buyer-Intent Radar**: `POST https://api.apify.com/v2/acts/kkhome~youtube-channel-comments-monitor/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **Google Ads Transparency Monitor**: `POST https://api.apify.com/v2/acts/kkhome~google-ads-transparency-scraper/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **Google Play & Apple App Store Churn Reviews**: `POST https://api.apify.com/v2/acts/kkhome~google-play-reviews-scraper/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **Ecommerce Store Leads (68.1K+ Stores)**: `POST https://api.apify.com/v2/acts/kkhome~store-tech-leads/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **SEC EDGAR Form D & XBRL Filings**: `POST https://api.apify.com/v2/acts/kkhome~sec-edgar-funding-leads/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **Y Combinator Startup Leads & ATS Signals**: `POST https://api.apify.com/v2/acts/kkhome~yc-startup-founder-leads/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **Workday Enterprise Jobs**: `POST https://api.apify.com/v2/acts/kkhome~workday-jobs-scraper/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **App Reviews & Churn Leads**: `POST https://api.apify.com/v2/acts/kkhome~shopify-chrome-app-reviews/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
- **Unified 7-ATS Jobs**: `POST https://api.apify.com/v2/acts/kkhome~unified-ats-jobs/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`

---

## Running Tests

```sh
pytest -v
```

---

## License & Disclosure

Released under the [MIT License](LICENSE). Built and maintained by **Noctua Data** (`kkhome`), an independent AI-assisted software project querying strictly public endpoints without bypassing authentication or anti-bot walls.
