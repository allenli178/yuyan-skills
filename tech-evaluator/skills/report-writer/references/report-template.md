# 技术选型调研报告：{{技术类型}}

## 推荐排序
{{#each projects}}
{{@index + 1}}. {{name}}
   - 评分：{{score}}/10
   - 优势：{{advantages}}
   - 劣势：{{disadvantages}}

{{/each}}

## 风险提示
{{#each risk_alerts}}
- {{project}}：{{alert}}
{{/each}}

## 迁移成本估算
- 从无到有：{{cost_from_scratch}}
- 从其他{{技术类型}}迁移：{{cost_from_other}}

## 详细分析
{{#each projects}}
### {{name}}
- GitHub地址：{{url}}
- 核心指标：
  - Stars：{{stats.stars}}
  - Forks：{{stats.forks}}
  - 最近6个月commit数：{{stats.recent_commits_6m}}
  - 主要语言：{{stats.language}}
  - 许可证：{{stats.license}}
- 社区健康度：
  - Issue响应速度：{{community.issue_response_time}}
  - PR合并率：{{community.pr_merge_rate}}
  - 核心维护者数量：{{community.core_maintainers}}
  - 社区健康度评分：{{community.community_health_score}}
- 文档质量：{{doc.documentation_quality}}
- 主要功能：{{doc.features.其他功能}}
{{/each}}