#!/usr/bin/env bash
# Noctua Data 官方 MCP Registry（10 个远程 Streamable HTTP 服务端）一键注册脚本（面向 Claude Code CLI）
# 说明：严禁硬编码 API 密钥，所有认证均通过本地环境变量 APIFY_TOKEN（或 APIFY_API_TOKEN）动态传入。

set -euo pipefail

# 定义全部 10 个官方 MCP Registry 远程 Streamable HTTP 服务端清单
# 格式：服务端简称|官方 Registry ID|远程 Streamable HTTP URL
MCP_SERVERS=(
  "google-ads-transparency-mcp|io.github.kkhomej33-netizen/google-ads-transparency-mcp|https://kkhome--google-ads-transparency-scraper.apify.actor/mcp"
  "app-store-reviews-mcp|io.github.kkhomej33-netizen/app-store-reviews-mcp|https://kkhome--google-play-reviews-scraper.apify.actor/mcp"
  "youtube-channel-comments-mcp|io.github.kkhomej33-netizen/youtube-channel-comments-mcp|https://kkhome--youtube-channel-comments-monitor.apify.actor/mcp"
  "ecommerce-store-leads-mcp|io.github.kkhomej33-netizen/ecommerce-store-leads-mcp|https://kkhome--store-tech-leads.apify.actor/mcp"
  "marketplace-app-reviews-mcp|io.github.kkhomej33-netizen/marketplace-app-reviews-mcp|https://kkhome--shopify-chrome-app-reviews.apify.actor/mcp"
  "unified-ats-jobs-mcp|io.github.kkhomej33-netizen/unified-ats-jobs-mcp|https://kkhome--unified-ats-jobs.apify.actor/mcp"
  "workday-jobs-mcp|io.github.kkhomej33-netizen/workday-jobs-mcp|https://kkhome--workday-jobs-scraper.apify.actor/mcp"
  "sec-edgar-funding-mcp|io.github.kkhomej33-netizen/sec-edgar-funding-mcp|https://kkhome--sec-edgar-funding-leads.apify.actor/mcp"
  "yc-startup-leads-mcp|io.github.kkhomej33-netizen/yc-startup-leads-mcp|https://kkhome--yc-startup-founder-leads.apify.actor/mcp"
  "noctua-b2b-intelligence-mcp|io.github.kkhomej33-netizen/noctua-b2b-intelligence-mcp|https://mcp.apify.com/?tools=kkhome/store-tech-leads,kkhome/shopify-chrome-app-reviews,kkhome/unified-ats-jobs,kkhome/workday-jobs-scraper,kkhome/sec-edgar-funding-leads,kkhome/yc-startup-founder-leads"
)

# 初始化默认命令行参数
LIST_ONLY=0
DRY_RUN=0
REMOVE_MODE=0
SCOPE="user"
ONLY_FILTER=""

# 打印命令行帮助信息
usage() {
  cat <<'EOF'
Usage: bash examples/claude_code_setup.sh [OPTIONS]

Register all 10 Noctua Data Official MCP Registry remote Streamable HTTP servers
into Claude Code using the APIFY_TOKEN environment variable (never hardcoded).

Options:
  --list                  List all 10 remote MCP servers and exit
  --dry-run               Print claude mcp commands without executing or leaking APIFY_TOKEN
  --scope <scope>         Claude Code config scope: user (default), project, or local
  --only <name1,name2>    Comma-separated subset of server names to register or remove
  --remove                Remove the selected servers from Claude Code instead of adding
  -h, --help              Show this help message

Examples:
  bash examples/claude_code_setup.sh --list
  bash examples/claude_code_setup.sh --dry-run
  export APIFY_TOKEN="your_apify_token"
  bash examples/claude_code_setup.sh
  bash examples/claude_code_setup.sh --scope project --only google-ads-transparency-mcp,yc-startup-leads-mcp
EOF
}

# 解析命令行参数
while [[ $# -gt 0 ]]; do
  case "$1" in
    --list)
      LIST_ONLY=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --remove)
      REMOVE_MODE=1
      shift
      ;;
    --scope)
      if [[ $# -lt 2 ]]; then
        echo "Error: --scope requires a value (user, project, or local)." >&2
        exit 2
      fi
      SCOPE="$2"
      shift 2
      ;;
    --only)
      if [[ $# -lt 2 ]]; then
        echo "Error: --only requires a comma-separated list of server names." >&2
        exit 2
      fi
      ONLY_FILTER="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown option '$1'. Run with --help for usage." >&2
      exit 2
      ;;
  esac
done

# 校验 Claude Code 作用域参数合法性
case "$SCOPE" in
  user|project|local)
    ;;
  *)
    echo "Error: invalid --scope '$SCOPE'. Must be one of: user, project, local." >&2
    exit 2
    ;;
esac

# 判断指定服务端名称是否命中 --only 过滤条件
matches_filter() {
  local candidate="$1"
  if [[ -z "$ONLY_FILTER" ]]; then
    return 0
  fi
  local item=""
  local old_ifs="$IFS"
  IFS=','
  for item in $ONLY_FILTER; do
    # 去除前后空白字符
    item="${item#"${item%%[![:space:]]*}"}"
    item="${item%"${item##*[![:space:]]}"}"
    if [[ "$item" == "$candidate" ]]; then
      IFS="$old_ifs"
      return 0
    fi
  done
  IFS="$old_ifs"
  return 1
}

# 模式一：仅列出全部（或过滤后的）官方 MCP Registry 远程服务端清单
if [[ "$LIST_ONLY" -eq 1 ]]; then
  printf "%-32s | %-58s | %s\n" "SERVER_NAME" "OFFICIAL_REGISTRY_ID" "STREAMABLE_HTTP_URL"
  printf "%-32s-+-%-58s-+-%s\n" "--------------------------------" "----------------------------------------------------------" "------------------------------------------------------------"
  matched=0
  for entry in "${MCP_SERVERS[@]}"; do
    IFS='|' read -r name registry_id url <<< "$entry"
    if matches_filter "$name"; then
      printf "%-32s | %-58s | %s\n" "$name" "$registry_id" "$url"
      matched=$((matched + 1))
    fi
  done
  if [[ "$matched" -eq 0 ]]; then
    echo "Error: no MCP servers matched --only '$ONLY_FILTER'." >&2
    exit 1
  fi
  echo ""
  echo "Total listed: ${matched} remote Streamable HTTP MCP server(s)."
  exit 0
fi

# 实际执行模式下校验依赖环境与 Apify API 令牌
TOKEN="${APIFY_TOKEN:-${APIFY_API_TOKEN:-}}"
if [[ "$DRY_RUN" -eq 0 ]]; then
  if ! command -v claude >/dev/null 2>&1; then
    echo "Error: 'claude' CLI not found in PATH." >&2
    echo "Install Claude Code first: npm install -g @anthropic-ai/claude-code" >&2
    exit 1
  fi
  if [[ "$REMOVE_MODE" -eq 0 && -z "$TOKEN" ]]; then
    echo "Error: APIFY_TOKEN environment variable is required to register remote servers." >&2
    echo "Get a free token (\$5/month free Apify credit): https://console.apify.com/settings/integrations" >&2
    echo "Then run: export APIFY_TOKEN=\"your_token\" && bash examples/claude_code_setup.sh" >&2
    exit 1
  fi
fi

# 遍历并执行注册、卸载或演练命令
processed=0
for entry in "${MCP_SERVERS[@]}"; do
  IFS='|' read -r name registry_id url <<< "$entry"
  if ! matches_filter "$name"; then
    continue
  fi
  processed=$((processed + 1))

  if [[ "$REMOVE_MODE" -eq 1 ]]; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      printf '[dry-run] claude mcp remove --scope %s %s\n' "$SCOPE" "$name"
    else
      echo "Removing ${name} (${registry_id}) from scope '${SCOPE}'..."
      claude mcp remove --scope "$SCOPE" "$name"
    fi
    continue
  fi

  if [[ "$DRY_RUN" -eq 1 ]]; then
    # 演练模式严格使用变量占位符，确保绝不向日志或终端泄露真实 APIFY_TOKEN
    printf '[dry-run] claude mcp add --transport http --scope %s %s "%s" --header "Authorization: Bearer ${APIFY_TOKEN}"\n' \
      "$SCOPE" "$name" "$url"
  else
    echo "Registering ${name} (${registry_id}) into scope '${SCOPE}'..."
    claude mcp add --transport http --scope "$SCOPE" "$name" "$url" \
      --header "Authorization: Bearer ${TOKEN}"
  fi
done

if [[ "$processed" -eq 0 ]]; then
  echo "Error: no MCP servers matched --only '$ONLY_FILTER'." >&2
  exit 1
fi

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo ""
  echo "Dry-run complete: ${processed} command(s) previewed (no changes made; APIFY_TOKEN masked)."
elif [[ "$REMOVE_MODE" -eq 1 ]]; then
  echo ""
  echo "Done: removed ${processed} Noctua MCP server(s) from Claude Code (scope: ${SCOPE})."
else
  echo ""
  echo "Done: registered ${processed} Noctua MCP server(s) into Claude Code (scope: ${SCOPE})."
  echo "Verify with: claude mcp list"
fi
