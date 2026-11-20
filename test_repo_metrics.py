#!/usr/bin/env python3
"""测试 TRAE 企业版 OpenAPI：分仓库 AI 贡献率（repo-metrics）

用法：
    python3 test_repo_metrics.py                          # 近 7 天，全部仓库
    python3 test_repo_metrics.py 2026-10-01 2026-10-29    # 指定日期范围
    python3 test_repo_metrics.py --repo github.com/chaucerhe/stock_scanner

凭证优先级：环境变量 TRAE_APP_ID / TRAE_APP_SECRET > trae-usage-mcp 项目的 .env
"""

import json
import os
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ENV_FILE = Path("/Users/bytedance/Documents/trae_projects/lenovo/trae-usage-mcp/.env")
DEFAULT_BASE_URL = "https://console.enterprise.trae.cn"


def load_credentials():
    """优先读环境变量，否则解析 trae-usage-mcp 的 .env"""
    cfg = {k: os.environ.get(k) for k in ("TRAE_BASE_URL", "TRAE_APP_ID", "TRAE_APP_SECRET")}
    if not (cfg["TRAE_APP_ID"] and cfg["TRAE_APP_SECRET"]):
        if ENV_FILE.exists():
            for line in ENV_FILE.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    cfg.setdefault(k.strip(), v.strip().strip('"').strip("'"))
                    if cfg.get(k.strip()) is None:
                        cfg[k.strip()] = v.strip().strip('"').strip("'")
    cfg["TRAE_BASE_URL"] = cfg.get("TRAE_BASE_URL") or DEFAULT_BASE_URL
    if not cfg.get("TRAE_APP_ID") or not cfg.get("TRAE_APP_SECRET"):
        sys.exit("缺少 TRAE_APP_ID / TRAE_APP_SECRET，请设置环境变量或检查 .env")
    return cfg


def post(url, payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    repo_filter = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--repo=")), None)

    if len(args) >= 2:
        start_date, end_date = args[0], args[1]
    else:
        end_date = date.today().isoformat()
        start_date = (date.today() - timedelta(days=7)).isoformat()

    cfg = load_credentials()
    base = cfg["TRAE_BASE_URL"].rstrip("/")

    # 1. 换取 access_token
    auth = post(f"{base}/openapi/v1/auth/token", {
        "app_id": cfg["TRAE_APP_ID"],
        "app_secret": cfg["TRAE_APP_SECRET"],
    })
    if auth.get("code") != 0:
        sys.exit(f"认证失败: {json.dumps(auth, ensure_ascii=False)}")
    token = auth["data"]["access_token"]
    print(f"[1/2] 认证成功，token: {token[:12]}...")

    # 2. 调用 repo-metrics
    payload = {
        "start_date": start_date,
        "end_date": end_date,
        "sort_by": "ai_contribution_rate",
        "order": "desc",
        "page": 1,
        "page_size": 100,
    }
    if repo_filter:
        payload["repo_urls"] = [repo_filter]

    print(f"[2/2] 请求 repo-metrics: {start_date} ~ {end_date}" + (f", repo={repo_filter}" if repo_filter else ""))
    result = post(f"{base}/openapi/v1/statistics/repo-metrics", payload, token)
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # 简要汇总
    data = result.get("data") or {}
    items = data.get("items") or []
    if items:
        print(f"\n共 {data.get('pagination', {}).get('total', len(items))} 个仓库：")
        for it in items:
            m = it["metrics"]
            print(f"  {it['repo_url']:<55} AI贡献率 {m['ai_contribution_rate']:>6.2f}%  "
                  f"({m['ai_commit_lines']}/{m['total_commit_lines']} 行)")


if __name__ == "__main__":
    main()
