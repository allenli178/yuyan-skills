# skills/community-analyzer/scripts/analyze_activity.py
# 分析GitHub仓库的社区活跃度，供后续Skill使用

import os
import requests
from datetime import datetime, timedelta

def analyze_activity(repo_url: str) -> dict:
    """分析仓库的社区活跃度，返回结构化的社区健康度数据"""
    parts = repo_url.rstrip('/').split('/')
    owner, repo = parts[-2], parts[-1]
    
    headers = {"Authorization": f"token {os.environ.get('GITHUB_TOKEN', '')}"}
    
    # 获取issues数据
    issues = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/issues",
        params={"state": "all", "per_page": 100},
        headers=headers
    ).json()
    
    # 获取PR数据
    pulls = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/pulls",
        params={"state": "all", "per_page": 100},
        headers=headers
    ).json()
    
    # 获取commits数据
    commits = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/commits",
        params={"per_page": 100},
        headers=headers
    ).json()
    
    # 分析issue响应速度
    issue_response_times = []
    for issue in issues:
        if issue.get('created_at') and issue.get('updated_at'):
            created = datetime.fromisoformat(issue['created_at'].replace('Z', '+00:00'))
            updated = datetime.fromisoformat(issue['updated_at'].replace('Z', '+00:00'))
            response_time = (updated - created).total_seconds() / 3600  # 转换为小时
            issue_response_times.append(response_time)
    
    avg_response_time = sum(issue_response_times) / len(issue_response_times) if issue_response_times else 0
    
    # 分析PR合并率
    merged_prs = [pr for pr in pulls if pr.get('state') == 'closed' and pr.get('merged')]
    pr_merge_rate = len(merged_prs) / len(pulls) if pulls else 0
    
    # 分析核心维护者
    commit_authors = {}
    for commit in commits:
        author = commit.get('author', {})
        if author.get('login'):
            commit_authors[author['login']] = commit_authors.get(author['login'], 0) + 1
    
    # 按commit数量排序，取前5名作为核心维护者
    core_maintainers = sorted(commit_authors.items(), key=lambda x: x[1], reverse=True)[:5]
    core_maintainer_count = len(core_maintainers)
    
    # 分析commit趋势
    # 这里简化处理，实际应该分析更长时间的趋势
    commit_trend = "稳定" if len(commits) > 50 else "下降"
    
    # 计算社区健康度评分
    health_score = 0.0
    if avg_response_time < 24:
        health_score += 0.3
    elif avg_response_time < 72:
        health_score += 0.2
    elif avg_response_time < 168:
        health_score += 0.1
    
    health_score += pr_merge_rate * 0.3
    health_score += min(core_maintainer_count / 5, 1.0) * 0.2
    health_score += (1.0 if commit_trend == "稳定" else 0.5) * 0.2
    
    # 风险提示
    risk_alert = "无明显风险"
    if avg_response_time > 168:
        risk_alert = "Issue响应速度较慢"
    elif pr_merge_rate < 0.5:
        risk_alert = "PR合并率较低"
    elif core_maintainer_count < 2:
        risk_alert = "核心维护者数量较少"
    elif commit_trend == "下降":
        risk_alert = "近期commit频率下降"
    
    return {
        "issue_response_time": f"{avg_response_time:.1f}小时" if avg_response_time > 0 else "未知",
        "pr_merge_rate": round(pr_merge_rate, 2),
        "core_maintainers": core_maintainer_count,
        "commit_trend": commit_trend,
        "community_health_score": round(health_score, 2),
        "risk_alert": risk_alert
    }

if __name__ == "__main__":
    # 测试示例
    test_url = "https://github.com/rabbitmq/rabbitmq-server"
    activity = analyze_activity(test_url)
    print("Community activity analysis:")
    for key, value in activity.items():
        print(f"{key}: {value}")