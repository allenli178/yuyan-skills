# skills/github-researcher/scripts/fetch_repo_stats.py
# 拉取GitHub仓库的关键指标，供后续Skill使用

import os
import requests
from datetime import datetime, timedelta

def fetch_repo_stats(repo_url: str) -> dict:
    """返回结构化的仓库健康度数据"""
    parts = repo_url.rstrip('/').split('/')
    owner, repo = parts[-2], parts[-1]
    
    headers = {"Authorization": f"token {os.environ.get('GITHUB_TOKEN', '')}"}
    
    # 基础信息
    base = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}",
        headers=headers
    ).json()
    
    # 最近6个月的commit频率
    since = (datetime.now() - timedelta(days=180)).isoformat()
    commits = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/commits",
        params={"since": since, "per_page": 100},
        headers=headers
    ).json()
    
    return {
        "stars": base.get("stargazers_count"),
        "forks": base.get("forks_count"),
        "open_issues": base.get("open_issues_count"),
        "last_push": base.get("pushed_at"),
        "license": base.get("license", {}).get("spdx_id"),
        "recent_commits_6m": len(commits),
        "language": base.get("language"),
        "archived": base.get("archived", False)
    }

if __name__ == "__main__":
    # 测试示例
    test_url = "https://github.com/rabbitmq/rabbitmq-server"
    stats = fetch_repo_stats(test_url)
    print("Repository stats:")
    for key, value in stats.items():
        print(f"{key}: {value}")