# 权限矩阵
* 为建议默认，未单独确认。所有操作受业务状态约束。

| 操作 | ADMIN | MANAGER | DELIVERY_AGENT |
|---|---|---|---|
| 查看全部货物、收货人、配送、财务、结算 | 是 | 是 | 是 |
| 创建修改货物及收货人、任意分配 | 是 | 是 | 是 |
| 删除尚未配送货物 | 是 | 是 | 是 |
| 删除无关联货物收货人 | 是 | 是* | 是* |
| 确认任意配送 | 是 | 是 | 是 |
| 退货任意货物 | 是 | 是 | 否 |
| 退货本人负责货物 | 是 | 是 | 是 |
| 创建修改删除任意手动及自动账目 | 是 | 是 | 是 |
| 创建任意送货人结算 | 是 | 是 | 是 |
| 取消结算 | 是 | 是* | 否* |
| 修改配送价格 | 是 | 是 | 否 |
| 创建、修改、启用及禁用送货人 | 是 | 是（UD-07 已确认） | 否 |
| 创建管理方、管理 ADMIN | 是 | 否 | 否 |
| 查看审计 | 是 | 是* | 否* |
| 导出可见数据 | 是 | 是 | 是 |
| 系统级设置 | 是 | 否 | 否 |

审计日志不提供修改删除接口。ADMIN 不绕过完整性约束。禁止通过修改角色字段自行提权。

## Confirmed user authorization (UD-01–UD-07)
User-related tentative recommendations are superseded by these decisions.

| Account | role | is_staff | is_superuser |
|---|---|---|---|
| Django superuser | ADMIN | True | True |
| Ordinary business administrator | ADMIN | False | False |
| Manager | MANAGER | False | False |
| Delivery agent | DELIVERY_AGENT | False | False |

UD-01: flags grant Django privileges, not business RBAC. ADMIN cannot bypass integrity. Phase 2.1 enforces only row invariants; no business permission classes are implemented. The custom User is deliberately unregistered in Django Admin: there are no User creation/change forms, role/deactivation actions or delete paths there. Ordinary users cannot access Admin. Do not register writable UserAdmin before services enforce all confirmed rules, including last-active-ADMIN protection, audit requirements and deletion policy. Direct privileged ORM/SQL writes can still bypass future cross-row business protections and require controlled operational procedures.

UD-02 requires explicit ordinary roles; UD-03 defines zh/fr/en (default zh); UD-04 defines case-insensitive identities. These are implemented model invariants, not grants of permission.

UD-05: do not deactivate or demote the last active ADMIN, defined solely by role and is_active. Full transaction and concurrency-safe enforcement is deferred to Phase 2.4. No partial protection is present.

UD-06: MANAGER user visibility is restricted to their own account and DELIVERY_AGENT accounts; other ADMIN/MANAGER accounts are hidden. UD-07: MANAGER may create/update/activate/deactivate DELIVERY_AGENT accounts, but cannot create or modify ADMIN/MANAGER accounts, promote agents, or grant either Django privilege. These rules are confirmed and deferred to Phases 2.3–2.4; user endpoints, selectors and services remain unimplemented.

## Authentication foundation status

No new public authentication authorization behavior is implemented. Existing permission classes and UD rules remain unchanged. Future Me/password change use session-aware Bearer checks; future login/refresh/logout enforce their approved CSRF contracts. CORS is not CSRF protection. RBAC remains Phase 2.3; user management remains Phase 2.4. The implemented test harness is only in the explicitly selected E2E URLConf; ordinary development/production URLConf and schemas exclude it. OutstandingToken and BlacklistedToken are unregistered from Admin.
