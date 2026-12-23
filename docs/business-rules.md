# 已确认业务规则 V1.0
## 第一轮
1. 单组织，管理方共享库存及财务总账。
2. 送货人可查看所有货物。
3. 送货人可分配任意送货人。
4. 每条货物记录全部送达后计费一次，不按数量或配送次数计费。
5. 确认送达时自动记账（确认人范围由第二轮扩展）。
6. 允许分批配送。
7. 每条货物仅一个送货人。
8. 每条货物仅一个收货人。
9. 收货人截止日期优先。
10. 收货人截止日期手动设置。
11. 管理方可修改配送费，默认 10 EUR。
12. 手动账目立即生效。
13. 送货人可查看所有送货人账目。
14. 允许直接修改删除账目。
15. 记录已付款及未付款金额。
16. 随时手动结算。
17. 允许退货并自动冲正。
18. 管理方创建送货人账号。
19. 收货人不登录。
20. 单仓库。

## 第二轮
21. 可先入库再分配。
22. 货物截止日期可空。
23. 送货人可确认任何送货人的配送。
24. 管理方可代为确认配送。
25. 部分送达后不可直接更换送货人，必须先处理已配送部分。
26. 部分送达后不可更换收货人。
27. 开始配送后不可修改总数量。
28. 所有用户可删除尚未配送的货物。
29. 超期仍可配送，仅提示。
30. 首次全部送达时采用当前配送价格。
31. 所有用户可修改删除自动账目。
32. 送货人可为任意送货人创建手动账目。
33. 送货人可修改删除所有手动账目。
34. ADMIN、MANAGER、对应送货人可处理退货。
35. 全部送达后部分退货，冲正全部费用；重新全部送达后重新计费。
36. 重新配送使用原始配送价格。
37. 允许超额结算，视为预付款。
38. 所有用户可为任意送货人创建结算。
39. 已付款账目仍可修改删除，重算余额并审计。
40. 支持送货人返款。
41. 收货人存在关联货物不得删除。
42. 收货人仅需名称及截止日期，无电话地址。
43. 中文、法语、英语。
44. V1 不需要照片或配送凭证。
45. 导出货物、收货人及财务账目。

补充：ADMIN 拥有全部业务权限，不绕过数据完整性。

## 技术解释
有效送达数量 = 配送合计 − 退货合计，范围 0..总数量。截止日期优先取收货人日期，否则货物日期；无日期不超期。超期按巴黎本地日期判断。
收入归分配的送货人，不归操作人。账目以送货人视角记录；INCOME 为组织支出，EXPENSE 为组织收入。余额 = 收入 − 支出 − 组织付款 + 送货人返款；取消结算不计入。负数表示预付或应返款。
原始价格快照不随账目编辑变化。计费状态独立于流水。退货冲正当前有效原始账目的有符号金额；已删除原始账目不重复扣款。重新配送使用首次价格。原流水已冲正后再编辑/删除，需同步调整对应冲正并审计。

## 未决实现边界（不是新增已确认规则）
- 独立修改或删除冲正流水后，再编辑原流水时如何协调人工调整，财务开发前明确，禁止静默覆盖。
- 自动账目归属、来源关联是否可编辑尚未明确；建议通过受控操作维护一致性。
- 建议有配送历史的货物不删除；已开始但未送达是否可删除需确认。取消仅允许无有效送达数量。全部退货后更换送货人建议允许；收货人历史关联建议保留。
- 结算取消、无关联收货人删除、账号禁用及审计查看权限采用权限文档建议默认，尚未单独确认。
- 零配送费是否允许、预付款与应返款展示区别、导出格式细节待实现时明确。

## Confirmed user decisions — Phase 2.1 (UD-01–UD-07)
These owner-confirmed decisions supersede tentative user recommendations above; rules 1–45 remain unchanged.

- **UD-01:** Business roles ADMIN, MANAGER and DELIVERY_AGENT are separate from Django permissions. Ordinary users, including ADMIN, have both Django flags false. Only Django superusers have both flags true and must be ADMIN. No staff-only account type exists in V1. Business RBAC must use role; no account bypasses integrity constraints. Model/manager/database enforcement implemented in Phase 2.1; business permission classes deferred.
- **UD-02:** Ordinary creation requires an explicit valid role, with no production model default. Missing, empty and unsupported roles are rejected. Superuser creation assigns ADMIN and rejects explicitly different roles. Implemented in Phase 2.1.
- **UD-03:** Preferred language is exactly zh, fr or en, default zh. Empty/unsupported values are rejected. This preference is independent of global Django language settings. Implemented in Phase 2.1; frontend translations deferred.
- **UD-04:** Usernames retain stored casing, with database-enforced uniqueness and lookup using PostgreSQL LOWER on both operands. Existing Django NFKC normalization during creation is preserved; no new normalization, automatic rename, merge or deletion is authorized. Implemented in Phase 2.1.
- **UD-05:** The last active ADMIN (role ADMIN and is_active=True, regardless of Django flags) cannot be deactivated or demoted. Confirmed, deferred to Phase 2.4 services with transactions and concurrency protection. No count-before-save check, signals or partial protection is implemented. Physical deletion must also be reviewed before user-management acceptance.
- **UD-06:** A MANAGER may view their own account and DELIVERY_AGENT accounts, but no other ADMIN or MANAGER accounts through user management. Confirmed; selectors/endpoints/permissions deferred to Phases 2.3–2.4.
- **UD-07:** A MANAGER may create, update, activate and deactivate DELIVERY_AGENT accounts only. They cannot create or modify ADMIN/MANAGER accounts, promote delivery agents to either role, grant Django privileges or bypass role restrictions. Confirmed; authorization/services/endpoints deferred to Phases 2.3–2.4.

## Confirmed authentication decisions — implementation remains partial

Original 45 rules and UD-01–07 above remain unchanged. The following owner-approved decisions describe the whole phase, not completed behavior.

 — whole Phase 2.2 context, NOT blanket implementation authorization
ID	Approved rule
AD-01	Access lifetime 15 minutes.
AD-02	Refresh sliding lifetime 7 days.
AD-03	Absolute session lifetime 30 days.
AD-04	Access token in browser memory; refresh token in HttpOnly Cookie.
AD-05	Refresh rotation on every successful refresh.
AD-06	PostgreSQL AuthSession is the session authority.
AD-07	Independent multi-device sessions are permitted.
AD-08	Logout revokes only the current session.
AD-09	Access credentials support immediate server-side revocation for subsequent authentication checks.
AD-10	Verified replay of a consumed, authentic, issued refresh token revokes only its entire associated session.
AD-11	Deactivating a user invalidates all sessions.
AD-12	Reactivation requires fresh login; old sessions must not revive.
AD-13	Change Password endpoint belongs to Phase 2.2.
AD-14	Password change revokes all sessions; all devices must log in again.
AD-15	New passwords: minimum 12 characters.
AD-16	No public self-service recovery in V1; authorized administrative reset later.
AD-17	No public registration.
AD-18	Login limits: 5 username failures/15 min and 30 IP attempts/15 min.
AD-19	Only a successful login updates last_login.
AD-20	Retain terminated session records for 30 days.
Additional already-approved requirements for future stages: PostgreSQL-backed atomic rate limits, 10 refresh attempts/minute per verifiable session, HTTP 429 + Retry-After, no permanent lockout. Username variants and unknown usernames cannot evade limits; fifth failure may be ordinary auth failure, later attempts at threshold are limited; IP counts successes and failures. Do not trust arbitrary forwarding headers. Password validators must reject common, numeric-only and user-similar new passwords; no forced special-character combinations or periodic change, no trimming or normalization, and shorter existing passwords must remain usable. Access/refresh credentials are never stored in localStorage/sessionStorage. All credential-bearing responses must be non-cacheable. Replay classification may only use cryptographically verified, genuinely issued credentials; unknown JTI and forged claims may not revoke arbitrary sessions. Real verified replay must revoke even when refresh rate-limit is exhausted, commit revocation before returning auth failure, and not affect other devices. Rotation and logout/password change are transactional. Preserve first-login versus refresh last_login semantics. Phase 2.5 must coordinate single-flight and cross-tab refresh. The later lifecycle cleanup keeps valid sessions, users, business and audit data; revoked retention begins at revoked_at, natural expiry retention at effective expiry. Document these as confirmed/planned, not as implemented.
