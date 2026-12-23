# 需求规格 SRS
## 范围
单组织单仓库，三角色，共享库存和财务。收货人不登录。排除多租户、多仓库、在线支付、照片、配送凭证、自由注册。

| ID | 功能 | 验收 |
|---|---|---|
| FR01 | 账号 | 登录、禁用、角色授权、管理方创建送货人 |
| FR02 | 货物 | CRUD、编号、名称、入库日期、数量、分配、截止日期 |
| FR03 | 收货人 | 名称、截止日期、总数量/已收/待收动态统计 |
| FR04 | 分配 | 任意用户分配，单收货人及单送货人 |
| FR05 | 配送 | 分批确认、历史、剩余量、超期提示 |
| FR06 | 退货 | 关联原配送，限制数量，自动冲正 |
| FR07 | 自动计费 | 全部送达一次计费，默认 10 EUR/记录 |
| FR08 | 总账 | 所有人查看及编辑删除任意手动/自动账目，即时生效 |
| FR09 | 结算 | 双向实际付款、部分付款、预付款、实时余额 |
| FR10 | 设置 | ADMIN/MANAGER 修改全局配送费 |
| FR11 | 审计 | 操作者、时间、前后值 |
| FR12 | Dashboard | 货物、配送、超期、财务统计 |
| FR13 | 导出 | 货物、收货人、财务 Excel/CSV |
| FR14 | 国际化 | 中文、法语、英语；响应式浏览器 |

## 非功能
HTTPS、密码哈希、RBAC、默认分页20、搜索筛选、事务一致性、幂等、金额两位小数、每日备份及恢复验证、CI lint/typecheck/test。性能目标及备份保留期未量化。

## 页面
/login、/dashboard、/goods、/goods/:id、/recipients、/recipients/:id、/delivery-agents、/delivery-agents/:id、/deliveries、/returns、/accounting、/accounting/agents/:id、/settlements、/users、/audit-logs、/settings、/profile。

## Confirmed authentication requirements and readiness

CONFIRMED, largely PLANNED: 15-minute access, 7-day sliding refresh, immutable 30-day session maximum, memory-only access, HttpOnly refresh cookie, refresh rotation, PostgreSQL authority and immediate session revocation. Independent device sessions; logout revokes one, password change/deactivation all; reactivation requires fresh login. Verified issued-refresh replay revokes only its session, even when limited; forged/unknown credentials cannot authorize revocation. Login alone updates last_login. No registration or self-service recovery.

New passwords require 12 characters plus common/numeric/user-similarity validation; preserve existing shorter-password login eligibility, no trimming/normalization, forced complexity or periodic change. Atomic PostgreSQL rate limits: 5 username failures/15min, 30 IP attempts/15min (including successes), 10 refresh attempts/min per verifiable session, 429/Retry-After and no permanent lockout. Do not trust arbitrary forwarded IP headers. Credential responses are non-cacheable. Terminated session retention is 30 days from revoked_at or effective natural expiry; preserve live sessions and business/audit data.

IMPLEMENTED foundation includes session schema/services, strict JWT configuration/validation, safe logging and isolated real-browser infrastructure. These are not runtime HTTP authentication claims. Credential authentication, endpoint integration, rotation/replay, limits, lifecycle hooks and real HTTPS remain deferred. Independent review and owner acceptance remain pending.
