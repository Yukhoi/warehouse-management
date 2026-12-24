# 开发路线图
| 阶段 | 交付 | 工作日估算 |
|---|---|---:|
| 0 | 需求及设计文档 | 已完成基线 |
| 1 | Monorepo、Docker、Django、React、PostgreSQL、CI、Custom User | 2 |
| 2 | JWT、RBAC、用户管理 | 3 |
| 3 | 收货人 CRUD、统计 | 2 |
| 4 | 货物 CRUD、分配、状态 | 3 |
| 5 | 分批配送、退货、事务、并发 | 4 |
| 6 | 自动计费、账目编辑删除、冲正 | 5 |
| 7 | 结算、预付、返款 | 3 |
| 8 | 设置及审计界面 | 2 |
| 9 | 前端业务页面、三语言 | 6 |
| 10 | Dashboard、Excel/CSV | 3 |
| 11 | E2E、安全、部署、备份 | 4 |

合计剩余约35工作日，估算非承诺。阶段5和6必须联合验收；在阶段5开始前建立价格、计费及审计所需最小模型，不能先上线无记账的配送。审计基础设施随首次业务写入实现，不等阶段8。每阶段先测试、实现、重构、审查。初始化不实现业务 CRUD。

## Phase 2 scope and current status
- Phase 1 application initialization exists in this checkout; its CI success was reported by the owner. The original documentation package described a planned initialization.
- **Phase 2.1 — User model review and validation:** implements UD-01–UD-04 model/manager/database invariants, factory and PostgreSQL tests, additive migration and documentation. Independent review and REV-001/REV-002 test remediation completed. Approved development migration users.0002_user_invariants applied on 2026-12-21; technical verification passed. Git commit, push, CI verification and owner acceptance remain pending; not finally accepted.
- **Phase 2.2 — Authentication:** not started by this task.
- **Phase 2.3 — Business authorization:** implement role permissions and UD-06/UD-07 visibility/management restrictions; currently deferred.
- **Phase 2.4 — User management:** implement services/endpoints with authorization, audit, and concurrency-safe UD-05 last-active-ADMIN deactivation/demotion protection. Review physical deletion and all privileged write paths, including any proposed UserAdmin. No count-before-save or signal shortcut is acceptable. UD-06/UD-07 management behavior remains deferred.

Confirmed decisions UD-01–UD-07 are recorded in business-rules.md. Existing 45 business rules are preserved. No authentication or other business module implementation is part of Phase 2.1.

## Owner-confirmed incremental authentication roadmap

Phase 2.1 is ACCEPTED per owner instruction; older pending statements above are historical. Phase 2.2.0 remains incomplete and unaccepted. Batch A (JWT configuration and blacklist foundation) is delivered for owner review only; the pre-existing work in other batches is preserved without acceptance. No later subphase has started.

| Subphase | Scope | Status |
|---|---|---|
| 2.2.0 | Foundation and Selenium infrastructure | Incomplete; Batch A review pending |
| 2.2.1 | CSRF GET | Deferred |
| 2.2.2 | Login, limits and CSRF | Deferred |
| 2.2.3 | Me and session-aware Bearer | Deferred |
| 2.2.4 | Refresh, rotation/replay/limits | Deferred |
| 2.2.5 | Logout | Deferred |
| 2.2.6 | Change Password | Deferred |
| 2.2.7 | Lifecycle/maintenance | Deferred |
| 2.2.8 | Integration, real HTTPS, independent security review | Deferred |
| 2.2.9 | Final delivery, separately authorized DB/Git and acceptance | Deferred |

Every stage requires TDD, applicable historical regressions and real Selenium checks, independent review and explicit owner acceptance before the next stage. Git staging/commit/push and development migrations need separate express authorization. No overall Phase 2.2 completion is claimed.


## Phase 2.2.1 — CSRF initialization (current status)

Phase 2.2.0 is owner-ACCEPTED at `bf6e9d3112ca63f634243ad3525b759daa42191a`; earlier pending-foundation statements are historical. Phase 2.2.1 received a conditional independent pass. Targeted remediation is implemented and awaits independent re-review and owner acceptance. Phase 2.2.2 and later remain PLANNED. No development authentication migration is applied by this task.

The approved remediation covers CSRF-REV-001, CSRF-REV-002 and ENH-01–05. The next gate is independent re-review followed by explicit owner acceptance. Login remains deferred.
