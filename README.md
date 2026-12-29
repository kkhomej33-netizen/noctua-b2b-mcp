# Noctua B2B Data & GTM MCP Server (v2.0)

[![noctua-b2b-mcp MCP server](https://glama.ai/mcp/servers/kkhomej33-netizen/noctua-b2b-mcp/badges/score.svg)](https://glama.ai/mcp/servers/kkhomej33-netizen/noctua-b2b-mcp)
[![M8ven Score](https://m8ven.ai/badge/mcp/kkhomej33-netizen-noctua-b2b-mcp-102vhh?v=f165697ca7aa681d53beed96cf5bb98b)](https://m8ven.ai/mcp/kkhomej33-netizen-noctua-b2b-mcp-102vhh?s=readme)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-2ea44f)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Official zero-dependency Model Context Protocol (MCP) server for **[Noctua Data](https://apify.com/kkhome)** — exposing 4 lightweight, browserless B2B intelligence & lead-enrichment engines plus 4 pre-configured Public Task presets for **Claude Desktop**, **Claude Code**, **Cursor**, **Antigravity**, **Glama**, **Clay**, and **n8n** workflows.

All cloud extraction engines execute on minimal **256 MB** serverless containers via official public APIs and clean SSR parsing, keeping platform compute overhead near **$0.00** with built-in cross-run deduplication.

---

## Exposed MCP Tools (v2.0 — 4 Live B2B Engines)

| MCP Tool | Underlying Cloud Engine | Built-In Verified Coverage | All-Inclusive PPE Rate |
| :--- | :--- | :--- | :--- |
| **`discover_ecommerce_store_leads`** | [`kkhome/store-tech-leads`](https://apify.com/kkhome/store-tech-leads) | **16,345+ Live Stores** (`10,148` Shopify + `6,197` custom-domain WooCommerce) + live web niche search, Web Pixels 2.0 sandbox decoding, verified emails (incl. Cloudflare decode), `isShopifyPlus` & monthly SaaS tech spend (`$/mo`) | **$2.00 / 1,000 stores** |
| **`search_workday_jobs`** *(New in v2.0)* | [`kkhome/workday-jobs-scraper`](https://apify.com/kkhome/workday-jobs-scraper) | **1,534+ Verified Fortune 500 & Tech Workday Portals** (~560,710 live jobs) via pure Workday CXS JSON API — pass company names (`NVIDIA`, `Adobe`), bare domains (`salesforce.com`), Workday URLs, or leave blank to search all portals + normalized salaries & 60+ B2B tech signals | **$1.00 / 1,000 jobs** |
| **`extract_app_reviews_and_churn_leads`** | [`kkhome/shopify-chrome-app-reviews`](https://apify.com/kkhome/shopify-chrome-app-reviews) | **3-in-1 Marketplaces** (`Shopify App Store`, `Chrome Web Store`, `WordPress.org`) + whole category benchmarks, `Built for Shopify` badges, Chrome manifest permissions, 8 pain/churn tags & live Shopify reviewer -> merchant domain/email resolution | **$1.00 / 1,000 items** |
| **`search_ats_jobs`** | [`kkhome/unified-ats-jobs`](https://apify.com/kkhome/unified-ats-jobs) | **4,066+ Employers** (~780,900 active jobs across `Workday`, `Greenhouse`, `Ashby`, `Lever`, `SmartRecruiters`, `Recruitee`, `Workable`) + bare domain auto-resolution, `postedWithinDays`, normalized salaries & 90+ B2B tech signals | **$1.50 / 1,000 jobs** |

---

## 4 Pre-Configured One-Click Public Tasks (Apify Store)

Test live sample output in one click in your browser or trigger directly via MCP Prompts (`prompts/list`) & MCP Resources (`noctua://catalog/public-tasks` / [`mcp/public_tasks.json`](mcp/public_tasks.json)):

| Public Task Preset | MCP Tool | Task ID | One-Click Store Landing Page |
| :--- | :--- | :--- | :--- |
| **US Shopify & WooCommerce Leads (Klaviyo + Emails)** | `discover_ecommerce_store_leads` | `yxkgu8aDOlY6gXaKd` | [Run Public Task](https://apify.com/kkhome/store-tech-leads/examples/us-shopify-woocommerce-klaviyo-emails) |
| **Fortune 500 Workday AI & Engineering Jobs** | `search_workday_jobs` | `250LYC2dPGH4HBhzM` | [Run Public Task](https://apify.com/kkhome/workday-jobs-scraper/examples/fortune-500-workday-ai-engineering-jobs) |
| **Shopify App Churn Leads With Verified Merchant Emails** | `extract_app_reviews_and_churn_leads` | `lcfsQTh9dUzu2XxcJ` | [Run Public Task](https://apify.com/kkhome/shopify-chrome-app-reviews/examples/shopify-app-churn-leads-with-emails) |
| **AI & Engineering Hiring Signals Across 7 ATS Platforms** | `search_ats_jobs` | `sSygyUqBdXLqwc9sr` | [Run Public Task](https://apify.com/kkhome/unified-ats-jobs/examples/ai-engineering-hiring-signals-multi-ats) |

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
        "kkhome/unified-ats-jobs,kkhome/store-tech-leads,kkhome/shopify-chrome-app-reviews,kkhome/workday-jobs-scraper"
      ],
      "env": {
        "APIFY_TOKEN": "<YOUR_APIFY_TOKEN>"
      }
    }
  }
}
```

---

## Companion Open-Source CLI (`noctua-ecom`)

Need to inspect a single Shopify or WooCommerce store's tech stack, Web Pixels 2.0, monthly SaaS spend, and contact emails locally for **$0 without an API token**? Pair this MCP server with our open-source zero-dependency CLI **`noctua-ecom`** (`ecom-tech inspect beardbrand.com --json`).

---

## Example Agent Prompts

- *"Search Fortune 500 Workday portals (`NVIDIA`, `salesforce.com`, `Adobe`) for Machine Learning roles posted in the last 14 days with disclosed salaries and B2B tech stack tags."*
- *"Discover 20 US skincare Shopify stores spending at least $100/month on apps that use Klaviyo but are missing the TikTok Pixel, with verified contact emails and cross-run deduplication."*
- *"Pull the newest 1-star and 2-star reviews on Klaviyo and Yotpo from the Shopify App Store, tag billing complaints, and resolve the unhappy merchants' live store domains and emails."*
- *"Find US remote Account Executive roles posted in the last 7 days across all 7 ATS platforms at companies mentioning HubSpot or Snowflake, including company domains and normalized salaries."*

---

## Clay / n8n / Make HTTP API Endpoints

- **Ecommerce Store Leads**: `POST https://api.apify.com/v2/acts/kkhome~store-tech-leads/run-sync-get-dataset-items?token=<YOUR_APIFY_TOKEN>`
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
