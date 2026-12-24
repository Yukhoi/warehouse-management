# Warehouse Management System
V1.0 · 2026-12-06

单组织、单仓库、多用户共享库存、配送及内部财务结算系统。中文、法语、英语。

技术基线：Python 3.13、Django 5.2 LTS、DRF、PostgreSQL 17、React 19、TypeScript、Vite、Node 24 LTS、Docker Compose。

Phase 2.2.0 已由负责人验收，基线提交为 `bf6e9d3112ca63f634243ad3525b759daa42191a`。Phase 2.2.1 CSRF API 独立审查有条件通过，两项整改已实现，等待独立复审及负责人验收。后续阶段未开始。

## 文档索引
- [需求](docs/requirements.md)
- [业务规则](docs/business-rules.md)
- [架构](docs/architecture.md)
- [数据库](docs/database-design.md)
- [权限](docs/permissions.md)
- [API](docs/api-design.md)
- [开发计划](docs/development-plan.md)
- [测试](docs/testing-strategy.md)
- [初始化](docs/initialization.md)
- [Agent 规范](AGENTS.md)

## Backend verification
Use Docker Compose with the existing `.env` configuration; never commit credentials.

```sh
docker compose up -d postgres-test
docker compose -f compose.yml -f compose.test.yml run --rm --no-deps backend uv run pytest -v
docker compose -f compose.yml -f compose.test.yml run --rm --no-deps backend uv run pytest tests/users -v
docker compose -f compose.yml -f compose.test.yml run --rm --no-deps backend uv run ruff check .
docker compose -f compose.yml -f compose.test.yml run --rm --no-deps backend uv run ruff format --check .
docker compose -f compose.yml -f compose.test.yml run --rm --no-deps backend uv run python manage.py check
docker compose -f compose.yml -f compose.test.yml run --rm --no-deps backend uv run python manage.py makemigrations --check --dry-run
```

The override selects the independent test PostgreSQL service. `--no-deps` avoids starting development PostgreSQL through merged Compose dependencies. Start postgres-test and wait for health before running these commands. The approved local development migration users.0002_user_invariants was applied and verified on 2026-12-21; further migrations require separate approval. User management/authentication and last-active-ADMIN protection remain future phases; User is intentionally unregistered in Django Admin.


## Phase 2.1 technical verification — 2026-12-21

REV-001 and REV-002 are resolved; all 60 original USR scenarios are covered. Before and after the approved development migration, 131 user tests and 132 complete backend tests passed. Post-migration targeted checks passed: 5 migration tests, 2 concurrency tests, and 47 authentication/async tests. No failures, skips or warnings were reported. Ruff lint/format, Django checks and migration consistency passed.

A protected custom-format development backup was created outside the repository and its archive table of contents verified before migration; a full restore was not tested. Compatibility checks found no invalid rows or username collision groups. All existing user fields and user/group/permission relationships were preserved by fingerprint comparison. One active ADMIN remains; natural-key lookup was verified, while real-account password authentication was not executed. PostgreSQL catalogs confirm validated CHECKs, a valid/ready LOWER(username) unique index, and retained exact username uniqueness. Only users.0002 was added to migration history; no target operations remain.

Technical verification is complete; Git staging/commit, push, CI verification and owner acceptance remain separate authorized steps. UD-05–UD-07 remain deferred to Phases 2.3–2.4. No JWT or other Phase 2.2 behavior was added. Original 45-rule numbering and consistency passed; verbatim preservation remains NOT VERIFIED without an independent original.

## Phase 2.2.0 foundation — implemented, not accepted

Phase 2.1 is owner-accepted at commit 90887442d1fe24ca23fb399362231b87ebfb6428; earlier pending statements above are historical. The foundation implements strict HS256 token validation, independently configured signing, PostgreSQL AuthSession authority, initial-pair persistence, internal read/check/revoke-one/revoke-all services, safe committed-event logging and isolated Selenium infrastructure. No public authentication views, serializers, routes or new global authenticator were added. HTTP authentication remains deferred.

Migration `users.0003_auth_session` remains unapplied to development. Do not apply it under this implementation task. Ordinary application startup now fails closed without separately provisioned JWT_SIGNING_KEY, JWT_ISSUER and JWT_AUDIENCE; see .env.example. Explicit test settings use an independent synthetic test key, never a production fallback. The cookie contract is configuration only; actual CSRF/cookie/HTTPS enforcement is deferred.

After verifying postgres-test routing and health, use the test override and `uv run --no-sync` commands above. Default pytest excludes browser tests; markers unit/integration/concurrency/e2e are registered. Actual browser tests use the standalone environment below, never merged with compose.yml:

```sh
docker compose -p wms-foundation-e2e -f compose.e2e.yml build backend-e2e
docker compose -p wms-foundation-e2e -f compose.e2e.yml up -d --wait db selenium
docker compose -p wms-foundation-e2e -f compose.e2e.yml run --rm --use-aliases backend-e2e
# Stop only this environment; never delete existing volumes/backups.
docker compose -p wms-foundation-e2e -f compose.e2e.yml stop db selenium
```

The runner is read-only, browser ports are not published, the network is internal, and PostgreSQL uses ephemeral storage and a non-superuser test role. Selenium 4.39.0 and the pinned Chrome image are verified under amd64 emulation on ARM64. Current results: 215 non-E2E tests passed; all 132 historical regressions passed separately; 2 actual browser tests passed. Four critical concurrency scenarios passed five consecutive runs. See testing-strategy.md for individual FND/E2E/AUTH traceability and actual evidence. Independent review and owner acceptance remain pending; no Git delivery or development migration is authorized here.


## Batch A — JWT configuration and blacklist foundation

This entry supersedes earlier whole-foundation readiness claims for this delivery. Phase 2.2.0 remains incomplete and unaccepted. Batch A preserves the pre-existing working tree and verifies FND-001–021. Baseline: 215 non-browser tests; after Batch A: 261 passed, 2 browser tests deliberately deselected. The original 150-test selection is verified separately. No browser work was performed in Batch A.

Private `_prepare_initial_tokens` and `_persist_prepared_refresh` primitives in users/tokens.py customize and verify final signed material before OutstandingToken persistence. They do not create sessions or establish eligibility. Integration with the pre-existing transactional session creation service is explicitly deferred to Batch B; no service, migration, endpoint, Docker or CI file was changed by Batch A. Migration users.0003_auth_session remains pending on development.


## Phase 2.2.0 targeted remediation — review pending

REV-001 and REV-002 are remediated locally: exact fractional session lifetimes are preserved while internal revocation verifies the trusted persisted refresh at its issuance instant; presented-credential validation remains strict at the current clock. Real session creation now uses the canonical Batch A preparation/persistence primitives. No duplicate signing implementation remains. New deterministic integration tests cover boundaries, integrity failures, rollback and canonical-path/JTI guarantees. Earlier counts and Batch A-only statements are historical; see testing-strategy.md for current results. The phase is not accepted; independent re-review remains required. Development migration 0003 and all later phases remain unauthorized.

Current remediation results: **289 non-E2E tests passed**, all **132 historical regressions** and **46 Batch A cases** passed, and **2 real Selenium tests passed**. Four critical concurrency scenarios passed five consecutive runs. These results supersede earlier snapshot counts; independent re-review is pending.


## Phase 2.2.1 — CSRF initialization (current status)

Phase 2.2.0 is owner-ACCEPTED at `bf6e9d3112ca63f634243ad3525b759daa42191a`; earlier pending-foundation statements are historical. Phase 2.2.1 received a conditional independent pass. Targeted remediation is implemented and awaits independent re-review and owner acceptance. Phase 2.2.2 and later remain PLANNED. No development authentication migration is applied by this task.

Implemented: `GET /api/v1/auth/csrf/` → 200 `{ "csrf_token": "<masked-token>" }`, anonymous/no view authentication, never-cache. Native Django sets host-only csrftoken (HttpOnly, Lax, /; Secure in production). Age remains 31449600 seconds; isolated HTTP tests explicitly disable Secure. No JWT/session/account writes. HEAD initializes the cookie with no body; unsafe methods return 405.

Before targeted remediation, verification recorded 308 non-E2E passes (289 preserved + 19 new), 4 real Selenium passes (2 preserved + 2 new), 132 historical and 74 Batch A/remediation passes; four critical concurrency cases pass five runs. Full scenario/command/TDD evidence is in docs/testing-strategy.md. Test probe/harness remain absent from normal URLs/schema. HTTP only; future Login/Refresh/Logout and real HTTPS remain deferred. No Git delivery or development migration is authorized in this phase.

Targeted remediation addresses CSRF-REV-001 (sanitized failure reports and browser cookie handling) and CSRF-REV-002 (local 405/406 codes). See [current verification and limitations](docs/testing-strategy.md#targeted-csrf-remediation) for the five additional regression checks. Independent closure remains pending.
