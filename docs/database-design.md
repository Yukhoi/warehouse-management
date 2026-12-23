# 数据库设计
除系统设置外主键 UUID；金额 DECIMAL(12,2)，时间 TIMESTAMPTZ，业务日期 DATE。? 表示可空。FK 默认 PROTECT。User 已有 Phase 1 迁移；其他业务表仍为逻辑设计。

| 表 | 字段（除 id 外） |
|---|---|
| users | username unique, password hash, display_name, email?, phone?, role, preferred_language, is_active, is_staff, is_superuser, last_login?, created_at, updated_at |
| recipients | name, delivery_deadline, created_by_id, created_at, updated_at, deleted_at? |
| goods | reference unique, name, quantity, received_at DATE, delivery_deadline?, recipient_id?, delivery_agent_id?, status, original_delivery_fee?, notes, version, created_by_id, updated_by_id, created_at, updated_at, deleted_at? |
| deliveries | goods_id, recipient_id, delivery_agent_id, quantity, delivered_at, confirmed_by_id, idempotency_key unique, notes, created_at |
| goods_returns | goods_id, delivery_id, quantity, reason, returned_at, created_by_id, idempotency_key unique, created_at |
| delivery_fees | goods_id, delivery_agent_id, completion_delivery_id unique, cycle_number, fee_amount, status, earned_at, reversed_at?, created_at |
| ledger_entries | delivery_agent_id, delivery_fee_id?, goods_return_id?, reversal_of_id?, reason, amount, direction, source, transaction_date, created_by_id, updated_by_id, created_at, updated_at, deleted_at?, deleted_by_id? |
| settlements | reference unique, delivery_agent_id, amount, direction, payment_method, status, balance_before, balance_after, paid_at, notes, created_by_id, created_at, updated_at |
| system_settings | id integer fixed 1, delivery_fee default 10.00, currency EUR, timezone Europe/Paris, updated_by_id?, updated_at |
| audit_logs | actor_id, action, entity_type, entity_id string (UUID or integer), old_value JSONB?, new_value JSONB?, ip_address?, request_id, created_at |

User 继承 AbstractUser，首次迁移前配置 AUTH_USER_MODEL。所有 *_by_id、actor_id、delivery_agent_id 指向 users。

```mermaid
erDiagram
 USER ||--o{ GOODS : assigned
 RECIPIENT ||--o{ GOODS : receives
 GOODS ||--o{ DELIVERY : has
 GOODS ||--o{ GOODS_RETURN : has
 DELIVERY ||--o{ GOODS_RETURN : returned
 GOODS ||--o{ DELIVERY_FEE : earns
 DELIVERY ||--o| DELIVERY_FEE : completes
 DELIVERY_FEE ||--o{ LEDGER_ENTRY : generates
 GOODS_RETURN ||--o| LEDGER_ENTRY : reverses
 USER ||--o{ LEDGER_ENTRY : owns
 USER ||--o{ SETTLEMENT : owns
 USER ||--o{ AUDIT_LOG : acts
```
分配外键可空；图省略操作人等外键。

## 枚举
Role ADMIN/MANAGER/DELIVERY_AGENT；GoodsStatus IN_STOCK/ASSIGNED/IN_TRANSIT/PARTIALLY_DELIVERED/DELIVERED/RETURNED/CANCELLED；FeeStatus ACTIVE/REVERSED；LedgerDirection INCOME/EXPENSE；Source DELIVERY_FEE/MANUAL/REVERSAL；SettlementDirection ORGANIZATION_TO_AGENT/AGENT_TO_ORGANIZATION；Status PAID/CANCELLED；Method CASH/BANK_TRANSFER/OTHER。

## 约束
正整数数量、正金额（零费用待确认）；每货物最多一个 ACTIVE fee（部分唯一索引）；unique(goods_id, cycle_number)；每 fee 最多一个原始流水（含逻辑删除）；每原流水最多一个系统冲正关联。退货 goods 与 delivery.goods 一致；累计数量由锁定事务校验；送货人角色由 service 验证。历史记录不物理删除。编号用数据库序列。聚合使用独立子查询避免 JOIN 重复求和。结算快照不作为当前余额来源。
索引：goods(status, delivery_agent_id)、goods(recipient_id)、goods(received_at)、recipients(delivery_deadline)、deliveries(goods_id, delivered_at)、goods_returns(delivery_id)、ledger_entries(delivery_agent_id, transaction_date)、settlements(delivery_agent_id, paid_at)、audit_logs(entity_type, entity_id, created_at)。

## User implementation — Phase 2.1
The existing `users` table and AbstractUser fields are retained. UUID primary keys are generated with uuid4. Username remains max_length=150 with its inherited case-sensitive unique constraint; email remains optional (blank string, not SQL NULL), max_length=254, and non-unique. Phone is optional (blank string), max_length=30 and non-unique. Display name is required in model/forms, max_length=150. Role max_length=30 has choices ADMIN/MANAGER/DELIVERY_AGENT and **no default** (UD-02). Preferred language max_length=5 has choices zh/fr/en and default zh (UD-03). Existing password, is_active, is_staff, is_superuser, last_login, date_joined, first_name, last_name, groups and user_permissions remain inherited. created_at and updated_at are automatic timestamps. No table rename or duplicate inherited field is introduced.

Migration `users.0002_user_invariants` preserves `0001_initial` and adds:

| Constraint | Invariant |
|---|---|
| users_valid_role | role is ADMIN, MANAGER or DELIVERY_AGENT |
| users_valid_language | preferred_language is zh, fr or en |
| users_valid_django_privileges | both flags false, or ADMIN with both flags true; no staff-only accounts |
| users_username_lower_unique | UniqueConstraint(Lower("username")); stored casing unchanged |

UD-01 keeps business authorization separate from Django flags. UD-04 uniqueness is concurrency-safe in PostgreSQL, including bulk writes. Natural-key lookup applies database LOWER to both the column and input, sharing index collation rather than Python casefold or Django iexact semantics. Existing Django NFKC creation behavior remains; existing usernames are never rewritten. Unicode case equivalence follows the deployed PostgreSQL collation, not an additional universal casefold policy. Development collation observed: en_US.utf8. Collation/Unicode-library changes during infrastructure upgrades require reviewing/rebuilding affected indexes and checking collisions.

Migration preflight counts collision groups and invalid role/language/privilege rows and aborts without exposing identities or repairing data. Constraints remain authoritative if concurrent writes race the preflight. Applying constraints takes table/index locks; schedule deployment accordingly and rerun compatibility checks at deployment. Development migrations are not applied by this phase.

Validation boundaries: field choices validate model/forms; manager validates role/language without a full_clean query on every save and rejects ordinary elevated flags; full_clean validates constraints when explicitly called; save/update/bulk operations rely on PostgreSQL constraints. Future serializers provide client errors; future services enforce authorization. No save override or signals are added. UD-05 is a cross-row invariant requiring Phase 2.4 transactional services, not a row CHECK. UD-06/UD-07 do not add model-level authorization.

## AuthSession — Phase 2.2.0 implementation

IMPLEMENTED in `users.0003_auth_session`, table `auth_sessions`: UUID v4 PK, PROTECT User FK with auth_sessions related_name, globally unique nonempty current_refresh_jti (255), required created_at/last_refreshed_at/expires_at/absolute_expires_at, nullable revoked_at and revocation_reason (32). No raw token, status, device history or token FK. Seven CHECKs enforce timestamp ordering, strict created-before-absolute cutoff, paired nullable revocation fields, allowed reasons and revoked-after-created. Allowed reasons: LOGOUT, PASSWORD_CHANGED, USER_DEACTIVATED, REFRESH_REPLAY, SECURITY_REVOCATION.

Partial indexes: auth_session_live_user(user_id) and auth_session_live_expiry(expires_at) for unrevoked rows; auth_session_revoked_time(revoked_at) for revoked rows. PK/JTI supply their own indexes; the automatic full user FK index is disabled. User fields and historical migrations are unchanged. Constraint tests and physical catalog/index checks passed against PostgreSQL. Dedicated fresh/upgrade tests preserve every synthetic User field, including password hashes, without displaying them. Development migration is not authorized or applied.

IMPLEMENTED internal service invariants: immutable 30-day absolute cutoff; ACTIVE/EXPIRED/REVOKED derived from timestamps/revocation, separately checked active-user eligibility; atomic issuance/revocation and logical OutstandingToken JTI correlation. Blacklist app already existed before this task. Its raw refresh persistence and backups are sensitive. Rate-limit models remain deferred; none added.


Blacklist uses the installed library's supported migrations and OutstandingToken/BlacklistedToken tables; the app already existed. AuthSession has no physical token FK. Final signed refresh, user, JTI and UTC expiration match OutstandingToken exactly. Both token tables are unregistered from Django Admin. Raw refresh persistence and backups remain sensitive. The dedicated migration tests use only pytest-created databases in the independent ephemeral PostgreSQL service; no development migration has run.
