# Agent 开发规范
开始前阅读 README 和 docs。business-rules.md 中已确认规则优先；未决规则不得擅自确定。

- 每次只实现指定阶段，先检查代码、制定计划，再 RED → GREEN → REFACTOR → Review。
- 后端验证权限；ADMIN 不绕过完整性约束。禁止通过 Django Admin 绕过业务 service。
- 金额 Decimal；数据库 UTC；显示 Europe/Paris；日期截止按巴黎本地日期判断。
- 核心配送、退货、财务及审计使用原子事务，不使用 signals 隐式记账。
- 真实 PostgreSQL 集成及并发测试，不以 SQLite 替代。
- 不提交密钥、.env、密码或 Token；不执行未经授权的破坏性操作或 Git push。
- 三语言使用翻译键；API 错误提供稳定错误码。
- 每次汇报文件变更、测试命令及实际结果、风险、未决事项。不得虚报测试。
