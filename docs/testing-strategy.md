# 测试策略
pytest/pytest-django + 真实 PostgreSQL；DRF APIClient；Vitest/RTL；Playwright。CI 执行 Ruff、ESLint、类型检查、迁移检查、测试。并发测试使用独立连接及事务测试模式。

| ID | 场景 | 预期 |
|---|---|---|
| T01 | 零/负数量、无效分配 | 拒绝 |
| T02 | 任意用户查看及分配 | 成功 |
| T03 | 部分配送 3/10 | 无收入 |
| T04 | 剩余 7/10 或一次 10/10 | 一次 10 EUR |
| T05 | 非负责送货人确认 | 收入归分配者 |
| T06 | 超量或重复请求 | 不超量、不重复记账 |
| T07 | 并发完成 | 唯一有效计费 |
| T08 | 记账失败 | 配送回滚 |
| T09 | 未完成时退货 | 无冲正 |
| T10 | 完成后部分退货 | 全额冲正 |
| T11 | 改价后重新送达 | 原始价格 |
| T12 | 重复/超量退货 | 不重复冲正/拒绝 |
| T13 | 自动收入改15后退货 | 冲正15，重送仍10 |
| T14 | 自动收入删除后退货 | 不重复扣款 |
| T15 | 已冲正原账目修改删除 | 同步调整并审计；独立人工冲正边界待定 |
| T16 | 任意用户创建/编辑/删除账目 | 即时重算余额 |
| T17 | 部分付款、超额付款、返款 | 正确有符号余额 |
| T18 | 并发结算与账目编辑 | 一致余额、无丢失更新 |
| T19 | 已付款账目编辑 | 重算余额，付款历史保留 |
| T20 | 收货人截止日期覆盖、超期配送 | 正确提醒，不阻止 |
| T21 | 配送开始后改数量、部分送达后改分配 | 拒绝 |
| T22 | 有关联货物的收货人删除 | 拒绝 |
| T23 | 非对应送货人退货 | 拒绝 |
| T24 | 送货人改价/创建账号、管理方提权 | 拒绝 |
| T25 | 禁用账号访问 | 拒绝 |
| T26 | 三语言、导出、筛选分页 | 正确且权限一致 |
| T27 | 过期版本编辑 | 409 |
| T28 | 审计失败 | 业务回滚 |

验收需提供真实测试结果、迁移检查和已知限制。未明确边界不得以猜测写成固定业务测试。

## Phase 2.1 user-model acceptance coverage
Tests live under `backend/tests/users/`; factories use deterministic sequences and hashed passwords. A test-only default DELIVERY_AGENT role does not change production creation requirements.

| Scenario ID | Requirement | Test file (under backend/tests/users/) | Test function or parametrized case | Coverage status |
|---|---|---|---|---|
| USR-001 | AUTH_USER_MODEL points to the custom User model. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-002 | User inherits from AbstractUser. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-003 | User primary key is a UUID. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-004 | UUID values are generated automatically. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-005 | Multiple users receive distinct UUID values. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-006 | An ordinary user can be created with a valid username. | `test_model.py` | `test_explicit_ordinary_roles` | COVERED |
| USR-007 | Duplicate identical usernames are rejected. | `test_model.py` | `test_database_username_uniqueness [Enzo/enzo/ENZO]` | COVERED |
| USR-008 | Case-insensitive duplicate usernames are rejected. | `test_model.py` | `test_database_username_uniqueness [Enzo/enzo/ENZO]` | COVERED |
| USR-009 | Enzo and enzo cannot coexist. | `test_model.py` | `test_database_username_uniqueness [Enzo/enzo/ENZO]` | COVERED |
| USR-010 | Enzo and ENZO cannot coexist. | `test_model.py` | `test_database_username_uniqueness [Enzo/enzo/ENZO]` | COVERED |
| USR-011 | PostgreSQL enforces case-insensitive uniqueness when manager validation is bypassed. | `test_model.py` | `test_database_username_uniqueness [Enzo/enzo/ENZO]` | COVERED |
| USR-012 | Case-insensitive username lookup returns the correct user. | `test_model.py` | `test_lookup_and_authentication_preserve_casing [Enzo/enzo/ENZO]` | COVERED |
| USR-013 | Lookup of a nonexistent username raises the expected exception. | `test_model.py` | `test_missing_lookup` | COVERED |
| USR-014 | Original username casing is preserved. | `test_model.py` | `test_lookup_and_authentication_preserve_casing [Enzo/enzo/ENZO]` | COVERED |
| USR-015 | ADMIN creation succeeds with an explicit role. | `test_model.py` | `test_explicit_ordinary_roles [ADMIN/MANAGER/DELIVERY_AGENT]` | COVERED |
| USR-016 | MANAGER creation succeeds with an explicit role. | `test_model.py` | `test_explicit_ordinary_roles [ADMIN/MANAGER/DELIVERY_AGENT]` | COVERED |
| USR-017 | DELIVERY_AGENT creation succeeds with an explicit role. | `test_model.py` | `test_explicit_ordinary_roles [ADMIN/MANAGER/DELIVERY_AGENT]` | COVERED |
| USR-018 | Ordinary user creation without a role is rejected. | `test_model.py` | `test_role_required [extra0/extra1/extra3]` | COVERED |
| USR-019 | An empty role is rejected. | `test_model.py` | `test_role_required [extra0/extra1/extra3]` | COVERED |
| USR-020 | An unsupported role is rejected. | `test_model.py` | `test_role_required [extra0/extra1/extra3]` | COVERED |
| USR-021 | Invalid role values are rejected by the database when manager validation is bypassed. | `test_model.py` | `test_database_invariants_bypass_manager [role/language/privilege cases]` | COVERED |
| USR-022 | Ordinary ADMIN has is_staff=False. | `test_model.py` | `test_explicit_ordinary_roles [ADMIN/MANAGER/DELIVERY_AGENT]` | COVERED |
| USR-023 | Ordinary ADMIN has is_superuser=False. | `test_model.py` | `test_explicit_ordinary_roles [ADMIN/MANAGER/DELIVERY_AGENT]` | COVERED |
| USR-024 | MANAGER has no elevated Django privileges. | `test_model.py` | `test_explicit_ordinary_roles [ADMIN/MANAGER/DELIVERY_AGENT]` | COVERED |
| USR-025 | DELIVERY_AGENT has no elevated Django privileges. | `test_model.py` | `test_explicit_ordinary_roles [ADMIN/MANAGER/DELIVERY_AGENT]` | COVERED |
| USR-026 | Ordinary creation rejects invalid elevated privilege flags. | `test_model.py` | `test_ordinary_creation_rejects_elevation` | COVERED |
| USR-027 | create_superuser automatically assigns ADMIN. | `test_model.py` | `test_superuser_and_password_security` | COVERED |
| USR-028 | Django superuser has is_staff=True. | `test_model.py` | `test_superuser_and_password_security` | COVERED |
| USR-029 | Django superuser has is_superuser=True. | `test_model.py` | `test_superuser_and_password_security` | COVERED |
| USR-030 | create_superuser rejects MANAGER. | `test_model.py` | `test_invalid_superuser [role/flag cases]` | COVERED |
| USR-031 | create_superuser rejects DELIVERY_AGENT. | `test_model.py` | `test_invalid_superuser [role/flag cases]` | COVERED |
| USR-032 | create_superuser rejects is_staff=False. | `test_model.py` | `test_invalid_superuser [role/flag cases]` | COVERED |
| USR-033 | create_superuser rejects is_superuser=False. | `test_model.py` | `test_invalid_superuser [role/flag cases]` | COVERED |
| USR-034 | Invalid role and privilege combinations are rejected at the database level. | `test_model.py` | `test_database_invariants_bypass_manager [role/language/privilege cases]` | COVERED |
| USR-035 | Django superuser creation remains compatible with createsuperuser. | `test_model.py` | `test_createsuperuser_command` | COVERED |
| USR-036 | Passwords are not stored in plaintext. | `test_model.py` | `test_password_and_unusable_semantics` | COVERED |
| USR-037 | Correct passwords pass check_password(). | `test_model.py` | `test_password_and_unusable_semantics` | COVERED |
| USR-038 | Incorrect passwords fail check_password(). | `test_model.py` | `test_password_and_unusable_semantics` | COVERED |
| USR-039 | Django unusable-password behavior is preserved. | `test_model.py` | `test_password_and_unusable_semantics` | COVERED |
| USR-040 | UserFactory-generated passwords are correctly hashed. | `test_factory.py` | `test_factory_roles_languages_and_password` | COVERED |
| USR-041 | Default preferred_language is zh. | `test_model.py` | `test_default_language` | COVERED |
| USR-042 | Explicit zh is accepted. | `test_model.py` | `test_languages [zh/fr/en]` | COVERED |
| USR-043 | Explicit fr is accepted. | `test_model.py` | `test_languages [zh/fr/en]` | COVERED |
| USR-044 | Explicit en is accepted. | `test_model.py` | `test_languages [zh/fr/en]` | COVERED |
| USR-045 | Unsupported language values are rejected. | `test_model.py` | `test_invalid_language [de/empty]` | COVERED |
| USR-046 | Empty language values are rejected. | `test_model.py` | `test_invalid_language [de/empty]` | COVERED |
| USR-047 | Invalid language values are rejected at the database level. | `test_model.py` | `test_database_invariants_bypass_manager [role/language/privilege cases]` | COVERED |
| USR-048 | display_name is persisted correctly. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-049 | Optional email may be omitted. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-050 | Optional phone may be omitted. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-051 | Active account state is persisted correctly. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-052 | Inactive account state is persisted correctly. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-053 | created_at is populated automatically. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-054 | updated_at changes after a normal persisted model update. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-055 | last_login may be empty. | `test_model.py` | `test_configuration_uuid_and_profile` | COVERED |
| USR-056 | UserFactory supports all three business roles. | `test_factory.py` | `test_factory_roles_languages_and_password` | COVERED |
| USR-057 | UserFactory generates unique usernames. | `test_factory.py` | `test_factory_unique_inactive_and_superuser` | COVERED |
| USR-058 | UserFactory supports inactive accounts. | `test_factory.py` | `test_factory_unique_inactive_and_superuser` | COVERED |
| USR-059 | UserFactory supports all three preferred languages. | `test_factory.py` | `test_factory_roles_languages_and_password` | COVERED |
| USR-060 | UserFactory does not accidentally grant elevated privileges. | `test_factory.py` | `test_factory_roles_languages_and_password` | COVERED |

Additional PostgreSQL integration tests exercise concurrent case-variant bulk inserts on separate connections, Unicode LOWER lookup, Django's existing NFKC creation, async manager validation, and absence of User Admin write paths. MigrationExecutor tests upgrade representative Phase 1 records without changing any fields and reject each conflict category without automatic repair. Tests initialize a fresh database from the complete migration history; no SQLite substitution.

Run `docker compose up -d postgres-test`, then `docker compose -f compose.yml -f compose.test.yml run --rm --no-deps backend uv run pytest tests/users -v` and the same command with `pytest -v` for the whole backend. The test override targets postgres-test on container port 5432, separate from the development service and volume. pytest creates/destroys its own `test_` database. `--no-deps` avoids Compose's merged dependency on development postgres; it requires postgres-test to be healthy first.

UD-01–UD-04 are exercised as model/manager/database invariants. UD-05 (last active ADMIN), UD-06 (MANAGER visibility), UD-07 (MANAGER account management) remain acceptance requirements for future services/permissions in Phases 2.3–2.4, not implemented or falsely tested here. Phase 2.1 remains subject to owner/architecture review and later CI verification.


## Phase 2.1 review remediation

REV-001 adds real Django authentication rejection and async regression tests; REV-002 replaces generic integrity-error acceptance with psycopg 3 structured diagnostics. No production behavior or username policy changes are part of remediation. New regression tests may pass immediately; no artificial RED phase or historical TDD claim is made.

### Supplemental scenarios

| Scenario IDs | Test file | Actual test function / cases | Coverage status |
|---|---|---|---|
| AUTH-SYNC-001, 006–008, 010 | test_model.py | test_lookup_and_authentication_preserve_casing [Enzo/enzo/ENZO], reused | COVERED |
| AUTH-SYNC-002–005, 009 | test_model.py | test_authentication_rejection [wrong-password/case-wrong-password/missing/inactive/unusable] | COVERED |
| AUTH-ASYNC-001, 006–008, 010 | test_postgresql.py | test_async_authentication_preserves_casing [AsyncEnzo/asyncenzo/ASYNCENZO] | COVERED |
| AUTH-ASYNC-002–005, 009 | test_postgresql.py | test_async_authentication_rejection [wrong-password/case-wrong-password/missing/inactive/unusable] | COVERED |
| ASYNC-PWD-001–002, 004 | test_postgresql.py | test_async_password_hashing [False/True] | COVERED |
| ASYNC-PWD-003 | test_postgresql.py | test_async_manager_valid_roles_languages, test_async_authentication_rejection [unusable] | COVERED |
| ASYNC-VALID-001 | test_postgresql.py | test_async_manager_requires_username [None/empty] | COVERED |
| ASYNC-VALID-002 | test_postgresql.py | test_async_manager_invalid_fields [missing/empty/None/unsupported role; empty/None/unsupported language] | COVERED |
| ASYNC-VALID-003 | test_postgresql.py | test_async_manager_valid_roles_languages [three roles × default/zh/fr/en], inactive and ordinary flags | COVERED |
| ASYNC-VALID-004 | test_postgresql.py | test_async_manager_rejects_elevation [staff/superuser/both] | COVERED |
| ASYNC-VALID-005 | test_postgresql.py | test_async_manager_rejects_invalid_superuser [non-ADMIN/invalid roles; false flags], test_async_password_hashing [True] for automatic ADMIN | COVERED |
| PROFILE-VALID-001 | test_model.py | test_display_name_validation [valid/empty] | COVERED |
| PG-CONCURRENT-001 | test_postgresql.py | test_concurrent_case_insensitive_insert | COVERED |
| PG-CONCURRENT-002 | test_postgresql.py | test_concurrent_case_insensitive_update | COVERED |
| UNICODE-BOUNDARY-001 | test_postgresql.py | test_unicode_identity_boundary [I/ı, İ/i, ß/SS, σ/ς, composed/decomposed é] | COVERED |

### Validation and identity boundaries

`display_name` is required at model/form validation boundaries: the test runs `full_clean()` with all other required fields valid and asserts only the display_name blank error. This does not imply save(), bulk writes or manager creation reject empty display names. Future serializers/services must validate required input.

UserFactory uses factory-boy's ordinary manager.create(), not create_user(). It hashes fixture passwords and relies on database invariants. Its explicit test-only role default is fixture preparation, not production manager validation. Existing factory role/language/password/flag assertions remain; production managers are exercised separately.

Unicode expectations derive from PostgreSQL LOWER equality under the configured collation, then independently check actual insert acceptance/rejection and unambiguous natural-key lookup. Tests do not impose Python casefold equivalence. Bulk inserts deliberately preserve composed/decomposed strings; the separate full-width manager test retains existing Django NFKC creation behavior. Outcomes can differ across collations without violating the confirmed policy.

### Concurrency and async execution

Concurrency workers use separate thread-local connections, verify different PostgreSQL backend PIDs, and execute independent atomic transactions. A 15-second barrier aligns attempts without claiming simultaneous SQL execution. Each transaction sets local statement_timeout=30s and lock_timeout=20s; settings expire on commit/rollback. Only SQLSTATE 23505 with diagnostic constraint_name users_username_lower_unique counts as expected rejection. CHECK/NOT NULL/foreign-key violations, timeouts and connection failures fail the test. Workers close connections in finally; executor results propagate exceptions. No sleeps are used. Update tests verify both rows survive and the losing row retains its original name.

Async scenarios use asyncio.run(), actual async ORM methods and aauthenticate(); connection cleanup runs through the same thread-sensitive executor as Django's async ORM. No pytest-asyncio dependency or synchronous database calls inside async scenarios are introduced.

### Verification record

Fresh pre-remediation baseline: 80 user tests passed (7.27s); 81 backend tests passed (6.87s), no failures/skips. Initial targeted remediation run: 56 passed, 75 deselected (5.01s). Final verification results are recorded below after execution. Development migration 0002 remains outside this task; no development writes are authorized.

Final remediation verification (2026-12-21):

| Verification | Actual result | Exit code |
|---|---|---|
| User suite | 131 passed; 0 failed/skipped | 0 |
| Complete backend | 132 passed; 0 failed/skipped | 0 |
| Sync authentication selection | 8 passed, 57 deselected | 0 |
| Async authentication selection | 8 passed, 42 deselected | 0 |
| Async manager/password selection | 31 passed, 19 deselected | 0 |
| Concurrent insertion + update, runs 1/2/3/4/5 | 2 passed, 48 deselected on every run | 0 each |
| Ruff lint | All checks passed | 0 |
| Ruff formatting | 25 files already formatted | 0 |
| Django check | No issues | 0 |
| Migration consistency | No changes detected | 0 |
| git diff --check and direct untracked whitespace inspection | No issues | 0 |

No test warnings were reported. Five successful concurrency runs support reliability but cannot prove absence of future flakiness.

Every test/static invocation used this container prefix after confirming postgres-test healthy, routing to postgres-test:5432, and separate development/test volumes:

```sh
docker compose -f compose.yml -f compose.test.yml run --rm --no-deps \
  -v "$PWD/backend:/app:ro" -e PYTHONDONTWRITEBYTECODE=1 backend
```

Commands executed after that prefix (sequentially; no concurrent pytest runs):

```sh
# Fresh baseline, before edits
uv run --no-sync pytest tests/users -q -p no:cacheprovider
uv run --no-sync pytest -q -p no:cacheprovider
# First targeted verification
uv run --no-sync pytest tests/users -q -p no:cacheprovider -k "authentication or async or concurrent or display_name or unicode_identity"
# Five consecutive repetitions
uv run --no-sync pytest tests/users/test_postgresql.py -q -p no:cacheprovider -k concurrent
# Separate final selections
uv run --no-sync pytest tests/users/test_model.py -q -p no:cacheprovider -k authentication
uv run --no-sync pytest tests/users/test_postgresql.py -q -p no:cacheprovider -k async_authentication
uv run --no-sync pytest tests/users/test_postgresql.py -q -p no:cacheprovider -k "async_manager or async_password"
# Final suites and quality gates
uv run --no-sync pytest tests/users -v -p no:cacheprovider
uv run --no-sync pytest -v -p no:cacheprovider
uv run --no-sync ruff check --no-cache .
uv run --no-sync ruff format --check --no-cache .
uv run --no-sync python manage.py check
uv run --no-sync python manage.py makemigrations --check --dry-run
```

Formatting was applied only to tests/users/test_model.py and tests/users/test_postgresql.py using `uv run --no-sync ruff format --no-cache` with those two explicit paths and the existing writable test mount. No production files were changed. File fingerprints against the fresh pre-edit snapshot identified only these two tests and this document as changed. All 60 original USR scenarios are individually mapped as COVERED; supplemental coverage does not renumber them.

REV-001 and REV-002 remediation completed; final Phase 2.1 acceptance remains pending. Original 45-rule verbatim preservation is NOT VERIFIED because no authoritative original was supplied; business-rules.md was unchanged. UD-05–UD-07 and Phase 2.2 remain deferred.


## Final development migration verification — 2026-12-21

This acceptance record supersedes earlier implementation/remediation statements that development migration 0002 was pending. The owner-authorized users.0002_user_invariants migration completed successfully against the verified local development database. The global and targeted pre-migration plans contained only that migration. A protected custom-format backup outside the repository passed pg_dump, non-empty file, permissions, SHA-256 and pg_restore table-of-contents checks. Full restore testing was not authorized or performed.

Pre-migration isolated PostgreSQL results: 131 user tests and 132 complete backend tests passed; Ruff lint/format, Django check and migration consistency passed. Post-migration results: 131 user tests, 132 complete backend tests, 5 targeted migration tests, 2 targeted concurrency tests and 47 authentication/async tests passed. No test failures, skips or warnings were reported; targeted selections deliberately deselected unrelated tests. Final static gates also passed. All commands exited 0.

Commands used the existing read-only container prefix documented above, with --no-sync, disabled pytest cache and bytecode generation. Exact pytest arguments were:

```sh
pytest tests/users -q -p no:cacheprovider
pytest -q -p no:cacheprovider
pytest tests/users/test_migrations.py -q -p no:cacheprovider
pytest tests/users/test_postgresql.py -q -p no:cacheprovider -k concurrent
pytest tests/users -q -p no:cacheprovider -k "authentication or async"
```

The first two ran both before and after development migration. Static gates were `ruff check --no-cache .`, `ruff format --check --no-cache .`, `python manage.py check`, and `python manage.py makemigrations --check --dry-run`, each through uv run --no-sync. Development commands used the base Compose configuration, never the test override. Targeted migrate users 0002_user_invariants --noinput ran with connection-scoped lock_timeout=15s and statement_timeout=60s. No unrestricted migrate, fake migration, manual record repair or invalid development-data writes were performed.

Before and after migration: 1 user, 1 active ADMIN, no collision groups or invalid role/language/privilege rows. Deterministic fingerprints verified every users column and both M2M tables unchanged; migration history increased by exactly the approved users.0002 record. Physical PostgreSQL catalogs verified all three CHECKs validated, users_username_lower_unique unique/valid/ready, and users_username_key retained. Existing ADMIN natural-key lookup succeeded for original/lower/upper inputs; actual password authentication was NOT EXECUTED. Password hash and usable status were preserved.

Technical verification passed; Git commit, push, CI verification and owner acceptance remain pending. No source, migration or test changes were made during acceptance. UD-05–UD-07 and Phase 2.2 remain deferred. Rules 1–45 are structurally complete and consistent with UD-01–UD-07; original-rule verbatim preservation remains NOT VERIFIED without an independent original. business-rules.md was unchanged.

## Phase 2.2.0 implementation and verification

Previous attempt: AuthSession, additive migration 0003, deterministic expiry utility and Selenium dependency. Continuation: JWT configuration/validation, session services, transaction/logging/concurrency, isolated real browser infrastructure, migration verification and local CI preparation. Earlier 150-test baseline was independently reproduced. Historical 132 tests remain unchanged. No HTTP authentication acceptance is inferred from foundation tests.

### Approved TD and FD decisions

| ID | Owner-approved decision |
|---|---|
| TD-01 | Develop one endpoint at a time; discrete foundation/maintenance work has its own phase. |
| TD-02 | Finish TDD and independent review, then obtain owner's explicit acceptance before the next phase. |
| TD-03 | Keep pytest, pytest-django, factory-boy, DRF APIClient, real PostgreSQL integration and concurrency tests. |
| TD-04 | Use pytest + Selenium for real browser E2E only, not as a replacement for API or DB tests. |
| TD-05 | Selenium becomes V1's primary E2E framework; retain existing Playwright tests, dependencies and workflows pending a separately authorized review. |
| TD-06 | Chrome Headless; verify actual CPU/image/browser/driver compatibility. |
| TD-07 | Docker-based Selenium Remote WebDriver; isolated E2E Compose setup. |
| TD-08 | Test-only HTML harness while the React auth UI does not exist. |
| TD-09 | Run all prior accepted regressions and applicable new Selenium checks at every subphase. |
| TD-10 | Recommend an independent commit after every acceptance; require separate express permission for staging, commit and push. |
| FD-01 | AuthSession belongs to the existing users app, not an independent authentication app. |
| FD-02 | User FK uses PROTECT. |
| FD-03 | Derive session state from timestamps and revocation; no status column. |
| FD-04 | HS256, independent JWT key, explicit Issuer/Audience, zero leeway. |
| FD-05 | Internal create/read/check/issue/revoke-one/revoke-all foundation services only; no public endpoints. |
| FD-06 | pytest, Django Live Server, Chrome and PostgreSQL on isolated Docker E2E network. |
| FD-07 | Default pytest excludes E2E; explicitly requested E2E fails visibly if infrastructure is unavailable. |
| FD-08 | HTTP browser foundation now; real HTTPS browser security validation at 2.2.8. |
| FD-09 | Local independent Browser E2E CI job permitted; no push or false remote CI claims. |
| FD-10 | FND-001–069 and E2E-F01–09 coverage targets; preserve all previous tests. |
| FD-11 | New migrations and isolated fresh/upgrade migration verification only; no development DB migration. |
| FD-12 | Add Selenium dev/test dependencies and necessary lockfile updates; retain Playwright; no unrelated upgrades. |

### Individual foundation traceability

References below are under `backend/tests/` unless identified as CLI. Actual final counts and commands are recorded in the verification section. All mapped tests execute in unit or real isolated PostgreSQL layers; all scenarios are COVERED.

| ID | Required scenario | Test / command evidence | Status | Layer | Actual result |
|---|---|---|---|---|---|
| FND-001 | HS256 configured and enforced. | `test_jwt_contract.py::test_jwt_configuration; test_unsafe_configuration` | COVERED | unit/configuration | PASS |
| FND-002 | Access lifetime 15 minutes. | `test_jwt_contract.py::test_jwt_configuration; test_unsafe_configuration` | COVERED | unit/configuration | PASS |
| FND-003 | Refresh lifetime 7 days. | `test_jwt_contract.py::test_jwt_configuration; test_unsafe_configuration` | COVERED | unit/configuration | PASS |
| FND-004 | Separate JWT key; no Django key fallback. | `test_jwt_contract.py::test_jwt_configuration; test_unsafe_configuration` | COVERED | unit/configuration | PASS |
| FND-005 | Production missing/invalid necessary signing configuration fails securely. | `test_jwt_contract.py::test_jwt_configuration; test_unsafe_configuration` | COVERED | unit/configuration | PASS |
| FND-006 | Issuer accepted only when correct; incorrect rejected. | `test_jwt_contract.py::test_invalid_claims` | COVERED | unit/configuration | PASS |
| FND-007 | Audience accepted only when correct; incorrect rejected. | `test_jwt_contract.py::test_invalid_claims` | COVERED | unit/configuration | PASS |
| FND-008 | Bad signature or tampered payload rejected. | `test_jwt_contract.py::test_bad_signature_algorithm; test_tampered_payload_rejected` | COVERED | unit/configuration | PASS |
| FND-009 | Unsupported algorithm rejected. | `test_jwt_contract.py::test_bad_signature_algorithm; test_tampered_payload_rejected` | COVERED | unit/configuration | PASS |
| FND-010 | Missing required claims rejected (exercise each required claim). | `test_jwt_contract.py::test_required_claims [each claim]` | COVERED | unit/configuration | PASS |
| FND-011 | Invalid claim types/UUIDs rejected; no unsafe DB side effects. | `test_jwt_contract.py::test_invalid_claims` | COVERED | unit/configuration | PASS |
| FND-012 | Access and refresh types cannot be interchanged. | `test_jwt_contract.py::test_token_types_not_interchangeable` | COVERED | unit/configuration | PASS |
| FND-013 | Token contents omit sensitive business/auth data. | `test_jwt_contract.py::test_valid_strict_claims; test_session_services.py::test_initial_pair_and_revocation` | COVERED | unit/configuration | PASS |
| FND-014 | Normal access lifetime. | `test_auth_foundation.py::test_normal_lifetimes` | COVERED | unit/configuration | PASS |
| FND-015 | Normal refresh lifetime. | `test_auth_foundation.py::test_normal_lifetimes` | COVERED | unit/configuration | PASS |
| FND-016 | Access capped by sliding deadline. | `test_auth_foundation.py::test_expiry_caps_and_rounds_down` | COVERED | unit/configuration | PASS |
| FND-017 | Access capped by absolute deadline. | `test_auth_foundation.py::test_absolute_deadline_caps_both_tokens` | COVERED | unit/configuration | PASS |
| FND-018 | Refresh capped by absolute deadline. | `test_auth_foundation.py::test_absolute_deadline_caps_both_tokens` | COVERED | unit/configuration | PASS |
| FND-019 | Exact sliding cutoff invalid; before-boundary valid. | `test_session_services.py::test_eligibility_boundaries` | COVERED | PostgreSQL integration | PASS |
| FND-020 | Exact absolute cutoff invalid; before-boundary valid. | `test_session_services.py::test_eligibility_boundaries` | COVERED | PostgreSQL integration | PASS |
| FND-021 | Integer seconds and sub-second edge cases never extend session cutoff; no expired-at-issuance token. | `test_auth_foundation.py::test_rejects_rounding_to_expired_at_issuance; test_session_services.py::test_insufficient_precision_cannot_persist_credential; test_admin_and_signed_precision` | COVERED | PostgreSQL integration | PASS |
| FND-022 | Valid session creation/persistence. | `test_auth_session.py::test_session_persistence_and_protection` | COVERED | PostgreSQL integration | PASS |
| FND-023 | UUID primary key. | `test_auth_session.py::test_session_persistence_and_protection` | COVERED | PostgreSQL integration | PASS |
| FND-024 | User FK integrity and PROTECT. | `test_auth_session.py::test_session_persistence_and_protection; test_session_services.py::test_session_foreign_key_enforced` | COVERED | PostgreSQL integration | PASS |
| FND-025 | Global refresh JTI uniqueness enforced by DB. | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-026 | Empty JTI rejected at DB. | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-027 | created_at ordering and strict absolute lifetime constraints. | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-028 | last_refreshed_at ordering constraint. | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-029 | Sliding <= absolute cutoff constraint. | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-030 | Revocation fields must both be null or both present (including SQL NULL cases). | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-031 | Unknown reason rejected at DB. | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-032 | Revoked time before creation rejected. | `test_auth_session.py::test_database_constraints [corresponding case]; test_foundation_migrations.py::inspect_schema` | COVERED | PostgreSQL integration | PASS |
| FND-033 | Same user can own multiple distinct sessions. | `test_auth_session.py::test_session_persistence_and_protection` | COVERED | PostgreSQL integration | PASS |
| FND-034 | AuthSession contains no full JWT field/data. | `test_session_services.py::test_admin_and_signed_precision` | COVERED | PostgreSQL integration | PASS |
| FND-035 | New session starts with correct initial cutoffs, pair and unchanged last_login. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-036 | Inactive user cannot obtain a new session. | `test_session_services.py::test_inactive_and_missing_user` | COVERED | PostgreSQL integration | PASS |
| FND-037 | Valid session recognized with matching current user. | `test_session_services.py::test_eligibility_boundaries` | COVERED | PostgreSQL integration | PASS |
| FND-038 | Revoked session ineligible. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-039 | Expired session ineligible. | `test_session_services.py::test_eligibility_boundaries` | COVERED | PostgreSQL integration | PASS |
| FND-040 | Inactive user's session ineligible even if timestamp-valid. | `test_session_services.py::test_eligibility_boundaries` | COVERED | PostgreSQL integration | PASS |
| FND-041 | Atomic one-session revocation and blacklist. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-042 | Other independent session unaffected. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-043 | Repeated revoke is idempotent. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-044 | Original revocation time/reason preserved. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-045 | Revoke all user's eligible sessions atomically. | `test_session_services.py::test_all_revocation_and_terminal_history` | COVERED | PostgreSQL integration | PASS |
| FND-046 | Another user unaffected. | `test_session_services.py::test_all_revocation_and_terminal_history` | COVERED | PostgreSQL integration | PASS |
| FND-047 | Issuance/persistence failure rolls back all new records (including outstanding token). | `test_session_services.py::test_faults_rollback [signing/session/outstanding/blacklist/missing/inconsistent]` | COVERED | PostgreSQL integration | PASS |
| FND-048 | Blacklist write failure rolls back revocation; multi-session fault leaves no partial writes. | `test_session_services.py::test_faults_rollback [signing/session/outstanding/blacklist/missing/inconsistent]` | COVERED | PostgreSQL integration | PASS |
| FND-049 | Terminal session cannot be restored via foundation APIs. | `test_session_services.py::test_all_revocation_and_terminal_history` | COVERED | PostgreSQL integration | PASS |
| FND-050 | OutstandingToken persisted for actual final issued refresh token and correct user. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-051 | BlacklistedToken persists and normal validation rejects blacklisted refresh. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-052 | OutstandingToken JTI and session current_refresh_jti match actual final refresh. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-053 | OutstandingToken.expires_at matches actual signed JWT exp. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-054 | AuthSession ID/owner and JWT sid/user_id match for both credentials. | `test_session_services.py::test_initial_pair_and_revocation` | COVERED | PostgreSQL integration | PASS |
| FND-055 | Fresh PostgreSQL migrations succeed. | `test_foundation_migrations.py::test_fresh_migration_schema` | COVERED | PostgreSQL integration | PASS |
| FND-056 | Upgrade from accepted Phase 2.1 schema succeeds. | `test_foundation_migrations.py::test_upgrade_preserves_phase21_users` | COVERED | PostgreSQL integration | PASS |
| FND-057 | Existing synthetic User data preserved across upgrade. | `test_foundation_migrations.py::test_upgrade_preserves_phase21_users` | COVERED | PostgreSQL integration | PASS |
| FND-058 | Existing password hash unchanged across upgrade, without logging hash. | `test_foundation_migrations.py::test_upgrade_preserves_phase21_users` | COVERED | PostgreSQL integration | PASS |
| FND-059 | Existing User invariants and all required constraints preserved. | `test_foundation_migrations.py::test_upgrade_preserves_phase21_users` | COVERED | PostgreSQL integration | PASS |
| FND-060 | Migration consistency check succeeds. | `python manage.py makemigrations --check --dry-run (actual CLI gate)` | COVERED | CLI/static | PASS |
| FND-061 | Production URLConf does not expose harness; ordinary schema omits it. | `test_foundation_configuration.py::test_normal_url_schema_isolation [DEBUG False/True]` | COVERED | unit/configuration | PASS |
| FND-062 | Ordinary development URLConf does not expose harness, even in DEBUG. | `test_foundation_configuration.py::test_normal_url_schema_isolation [DEBUG False/True]` | COVERED | unit/configuration | PASS |
| FND-063 | No Simple JWT default token endpoints (nor any new public auth API). | `test_foundation_configuration.py::test_normal_url_schema_isolation [DEBUG False/True]` | COVERED | unit/configuration | PASS |
| FND-064 | Security logging does not reveal sensitive credentials. | `test_foundation_transactions.py::test_actual_credentials_not_logged` | COVERED | PostgreSQL integration | PASS |
| FND-065 | No false success log after nested or ordinary rollback. | `test_foundation_transactions.py::test_logging_commit_and_rollback` | COVERED | PostgreSQL integration | PASS |
| FND-066 | Concurrent revocation of same session, stable first revocation metadata, one blacklist relation. | `test_foundation_transactions.py::test_competing_revocations [same]` | COVERED | PostgreSQL concurrency | PASS |
| FND-067 | Concurrent revocation of different sessions, valid final persisted state and no unrelated effects. | `test_foundation_transactions.py::test_competing_revocations [different]` | COVERED | PostgreSQL concurrency | PASS |
| FND-068 | Single-session revocation versus revoke-all, consistent final state. | `test_foundation_transactions.py::test_competing_revocations [all]` | COVERED | PostgreSQL concurrency | PASS |
| FND-069 | Concurrent/failing revoke operation produces no unauthorized partial state. | `test_foundation_transactions.py::test_competing_revocations [fault]` | COVERED | PostgreSQL concurrency | PASS |

### Browser traceability

| ID | Required scenario | Test evidence | Status | Layer | Actual result |
|---|---|---|---|---|---|
| E2E-F01 | Actual Remote WebDriver connected and session created. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F02 | Real Chrome Headless runs, report actual versions. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F03 | Django Live Server reachable from Chrome container. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F04 | HTML harness renders stable selectors. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F05 | Actual browser JavaScript runs. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F06 | User interaction triggers real Health API fetch and observed HTTP 200. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F07 | Verified isolated PostgreSQL DB reachable by app/test server. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F08 | Two independent browsers have isolated harmless cookies, not actual auth credentials. | `e2e/test_browser_infrastructure.py::test_real_browser_health_and_isolation`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |
| E2E-F09 | Driver fixtures release sessions and resources, including failure-safe teardown evidence. | `e2e/test_browser_infrastructure.py::test_driver_failure_safe_cleanup`; real Chrome | COVERED | Real Chrome + PostgreSQL | PASS |

### Runner and safety contracts

Registered markers: unit, integration, concurrency, e2e, with --strict-markers retained. Plain pytest deselects E2E; explicit `-m e2e` selects real browser tests and fails when isolated settings/infrastructure are absent. Marker expressions are preserved. Tests use actual asynchronous methods where applicable; historical tests remain unmodified. An explicit unavailable E2E run produced 2 setup errors rather than skips.

The standalone `compose.e2e.yml` must never be merged with development Compose. Its internal network contains only runner, Selenium and ephemeral PostgreSQL; no published ports or persistent DB volumes. `e2e_runner` is NOSUPERUSER/NOCREATEROLE with CREATEDB solely for pytest database creation. No development credentials or networks are inherited. Server binds 0.0.0.0:8081 and Chrome accesses backend-e2e:8081. The test verifies test_wms_test, database role and real Health API DB connectivity. Two actual drivers isolate a harmless synthetic cookie; this is not authentication/cookie-security evidence.

WebDriver readiness is bounded at 60 seconds; window 1440x900, implicit wait 0, explicit wait 10 seconds, page load 30 seconds, script 15 seconds, shared memory 2 GiB. Driver quit runs in finally and is tested after a synthetic exception. Grid inspection confirmed zero remaining sessions. Actual Chrome/driver: 143.0.7499.169 on pinned selenium/standalone-chrome:4.39.0-20251212 under amd64 emulation on ARM64. Current service logs contained no DBus/GPU warning lines; prior direct-smoke warnings did not reproduce in these successful remote runs. This is measured HTTP behavior only; HTTPS and real auth cookies remain deferred.

Foundation write lock order is User → UUID-ordered AuthSession → deterministic current OutstandingToken. Writes are atomic; revoked/expired sessions are never restored. Missing/inconsistent current token rows fail closed and roll back. Logging uses a strict event/field allowlist and on_commit, including nested outer rollback tests. Same-session/different-session/single-vs-all/failing-worker concurrency scenarios use separate backend PIDs, 15s barrier, transaction-local 20s lock/30s statement timeout and connection cleanup; all four passed five consecutive runs (4 passed each).

### Preserved approved AUTH backlog (all DEFERRED)


The existing 100 AUTH scenarios are the minimum for the entire authentication phase, not Phase 2.2.0. Preserve every ID and original meaning in the testing strategy. For each, report COVERED, PARTIALLY COVERED, MISSING, DEFERRED or NOT APPLICABLE, with actual test evidence and the intended later stage. For this phase, HTTP endpoint behavior must remain DEFERRED unless some independently verified pre-existing accepted behavior is relevant; do not mark it COVERED from lower-layer tests. A foundation-level property can be PARTIALLY COVERED when corresponding FND tests pass (e.g. lifetime caps, valid claims, revocation isolation). Do not implement endpoints or synthetic state-changing HTTP auth routes to turn the following into passing tests.
AUTH IDs	Scenarios, in ID order	Next applicable stage
001–005	ADMIN login; MANAGER login; DELIVERY_AGENT login; original-case username; lowercase username	2.2.2
006–010	Uppercase username; wrong password; nonexistent user; disabled user; unusable password	2.2.2
011–015	Missing username; missing password; empty username; empty password; invalid field types	2.2.2
016–020	Valid access; no refresh in JSON; safe user payload; successful login updates last_login; unsuccessful login creates no session and does not update last_login	2.2.2
021–025	Valid refresh; expired access does not prevent refresh; missing refresh cookie; expired refresh; bad signature	2.2.4
026–030	Malformed refresh; access pretending to be refresh; revoked refresh; disabled user; nonexistent user	2.2.4
031–035	New access; refresh rotation; old refresh blacklisted; replay old refresh; absolute lifetime respected	2.2.4
036–040	Logout 204; refresh revoked; cookie cleared; repeated logout; missing refresh cookie	2.2.5
041–045	Expired refresh logout; invalid refresh logout; instant access invalidation; other device unaffected; no false success on revocation failure	2.2.5
046–050	Valid access; missing authorization; wrong scheme; expired access; wrong access signature	2.2.3
051–055	Tampered token; refresh pretending to be access; disabled user; nonexistent user; revoked session	2.2.3
056–060	Expired session; current DB role; current DB user data; no sensitive response fields; user/session owner mismatch	2.2.3
061–065	HttpOnly; production Secure; SameSite; Cookie Path; bounded cookie lifetime	2.2.2 / 2.2.4 / 2.2.8
066–070	CSRF initialization; missing CSRF at Login; missing CSRF at Refresh; missing CSRF at Logout; mismatched CSRF	2.2.1 / 2.2.2 / 2.2.4 / 2.2.5
071–075	Untrusted origin; rate-limit threshold; case cannot bypass limit; uniform auth failure; logs omit passwords and full tokens	2.2.2 / 2.2.4 / 2.2.8 (logging foundation now)
076–080	Each login creates separate session; multi-device login; revoke-one isolation; revoke-all; reactivation never restores old session	2.2.2 / 2.2.5 / 2.2.6 / 2.2.7
081–085	Sliding renewal; no absolute extension; replay revokes session; same-token concurrent refresh at most once; different-session concurrent refresh	2.2.4
086–090	Refresh vs logout; refresh vs change password; rotation failure rollback; replay revocation persists despite auth failure; cleanup preserves valid session	2.2.4 / 2.2.5 / 2.2.6 / 2.2.7
091–095	Valid password change; wrong current password; unauthenticated change; short new password; common weak password	2.2.6
096–100	Same new/old password; correct hashing; old password cannot log in; new password can log in; all old sessions invalidated after change	2.2.6
Also preserve the supplemental full-phase security backlog. Foundation must cover the applicable JWT algorithm/issuer/audience/type/claim checks, expiry boundaries, lifetime cap, fresh and upgrade migration, user preservation, DB constraints, token persistence and atomicity, and safe logging as described above. Keep the rest explicitly deferred: unknown session UUID in HTTP auth; forged/unknown-JTI replay cannot revoke; refresh replay despite exhausted rate limit; exact cookie lifetime; login vs password change/deactivation, refresh vs deactivation, concurrent rate limits and cleanup vs refresh; numeric-only/user-similar/existing shorter passwords and whitespace preservation; password failure preserves sessions and revocation failure rolls back change; real CSRF checks, secret rotation, trusted/untrusted origin, CORS preflight/credential behavior, correct cookie deletion, refresh cookie cannot authenticate protected routes, reject refresh token body, failed refresh does not blindly clear cookie, no-store and unsupported HTTP methods; exact thresholds/Retry-After/automatic limit expiry/unknown username/PostgreSQL identity/forwarding headers/shared DB counters. Map each applicable future item to its implementing stage and 2.2.8 integration/review where necessary. Preserve original T01–T28 business scenarios as well. This task must not advance any deferred item by implementing a production feature.

### Individual AUTH backlog status (HTTP remains deferred)

| ID | Scenario | Evidence / status | Next stage |
|---|---|---|---|
| AUTH-001 | ADMIN login | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-002 | MANAGER login | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-003 | DELIVERY_AGENT login | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-004 | original-case username | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-005 | lowercase username | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-006 | Uppercase username | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-007 | wrong password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-008 | nonexistent user | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-009 | disabled user | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-010 | unusable password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-011 | Missing username | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-012 | missing password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-013 | empty username | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-014 | empty password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-015 | invalid field types | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-016 | Valid access | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-017 | no refresh in JSON | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-018 | safe user payload | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-019 | successful login updates last_login | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-020 | unsuccessful login creates no session and does not update last_login | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 |
| AUTH-021 | Valid refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-022 | expired access does not prevent refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-023 | missing refresh cookie | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-024 | expired refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-025 | bad signature | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-026 | Malformed refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-027 | access pretending to be refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-028 | revoked refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-029 | disabled user | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-030 | nonexistent user | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-031 | New access | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-032 | refresh rotation | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-033 | old refresh blacklisted | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-034 | replay old refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-035 | absolute lifetime respected | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-036 | Logout 204 | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-037 | refresh revoked | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-038 | cookie cleared | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-039 | repeated logout | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-040 | missing refresh cookie | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-041 | Expired refresh logout | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-042 | invalid refresh logout | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-043 | instant access invalidation | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-044 | other device unaffected | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-045 | no false success on revocation failure | DEFERRED — no HTTP endpoint implemented/tested | 2.2.5 |
| AUTH-046 | Valid access | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-047 | missing authorization | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-048 | wrong scheme | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-049 | expired access | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-050 | wrong access signature | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-051 | Tampered token | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-052 | refresh pretending to be access | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-053 | disabled user | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-054 | nonexistent user | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-055 | revoked session | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-056 | Expired session | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-057 | current DB role | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-058 | current DB user data | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-059 | no sensitive response fields | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-060 | user/session owner mismatch | DEFERRED — no HTTP endpoint implemented/tested | 2.2.3 |
| AUTH-061 | HttpOnly | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 |
| AUTH-062 | production Secure | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 |
| AUTH-063 | SameSite | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 |
| AUTH-064 | Cookie Path | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 |
| AUTH-065 | bounded cookie lifetime | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 |
| AUTH-066 | CSRF initialization | DEFERRED — no HTTP endpoint implemented/tested | 2.2.1 / 2.2.2 / 2.2.4 / 2.2.5 |
| AUTH-067 | missing CSRF at Login | DEFERRED — no HTTP endpoint implemented/tested | 2.2.1 / 2.2.2 / 2.2.4 / 2.2.5 |
| AUTH-068 | missing CSRF at Refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.1 / 2.2.2 / 2.2.4 / 2.2.5 |
| AUTH-069 | missing CSRF at Logout | DEFERRED — no HTTP endpoint implemented/tested | 2.2.1 / 2.2.2 / 2.2.4 / 2.2.5 |
| AUTH-070 | mismatched CSRF | DEFERRED — no HTTP endpoint implemented/tested | 2.2.1 / 2.2.2 / 2.2.4 / 2.2.5 |
| AUTH-071 | Untrusted origin | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 (logging foundation now) |
| AUTH-072 | rate-limit threshold | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 (logging foundation now) |
| AUTH-073 | case cannot bypass limit | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 (logging foundation now) |
| AUTH-074 | uniform auth failure | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 (logging foundation now) |
| AUTH-075 | logs omit passwords and full tokens | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.4 / 2.2.8 (logging foundation now) |
| AUTH-076 | Each login creates separate session | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-077 | multi-device login | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-078 | revoke-one isolation | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-079 | revoke-all | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-080 | reactivation never restores old session | DEFERRED — no HTTP endpoint implemented/tested | 2.2.2 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-081 | Sliding renewal | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-082 | no absolute extension | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-083 | replay revokes session | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-084 | same-token concurrent refresh at most once | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-085 | different-session concurrent refresh | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 |
| AUTH-086 | Refresh vs logout | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-087 | refresh vs change password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-088 | rotation failure rollback | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-089 | replay revocation persists despite auth failure | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-090 | cleanup preserves valid session | DEFERRED — no HTTP endpoint implemented/tested | 2.2.4 / 2.2.5 / 2.2.6 / 2.2.7 |
| AUTH-091 | Valid password change | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-092 | wrong current password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-093 | unauthenticated change | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-094 | short new password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-095 | common weak password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-096 | Same new/old password | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-097 | correct hashing | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-098 | old password cannot log in | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-099 | new password can log in | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |
| AUTH-100 | all old sessions invalidated after change | DEFERRED — no HTTP endpoint implemented/tested | 2.2.6 |

### Final local verification record — 2026-12-23

| Check | Actual result | Exit |
|---|---|---|
| Reconciled continuation baseline | 150 passed | 0 |
| Final default non-browser regression | 215 passed, 2 deselected | 0 |
| Historical tests/users + tests/integration | 132 passed | 0 |
| Browser-stopped isolated non-superuser regression | 215 passed, 2 deselected | 0 |
| Unit marker | 44 passed, 173 deselected | 0 |
| Integration marker | 15 passed, 202 deselected | 0 |
| Concurrency marker | 6 passed, 211 deselected | 0 |
| Critical concurrency repetitions 1–5 | 4 passed, 2 deselected each; 0.33/0.30/0.31/0.31/0.30s | 0 each |
| Dedicated fresh/upgrade migration run | 2 passed | 0 |
| Real browser runs | final: 2 passed, 215 deselected (11.72s); zero sessions remaining | 0 |
| Explicit unavailable E2E | 2 setup errors, zero skips (expected fail-closed proof) | 1 expected |
| Default collection | 215/217 collected, 2 E2E deselected | 0 |
| Parenthesized explicit E2E collection | 2/217 collected, 215 deselected | 0 |
| JWT and URL/config targeted final check | 44 passed | 0 |
| Ruff lint / format | all passed; 44 Python files formatted | 0 |
| Django check / migration consistency | no issues / no changes detected | 0 |
| Locked dependency metadata | uv lock --check --offline succeeded | 0 |
| Workflow YAML / standalone Compose | 3 workflow files parsed; Compose config --quiet passed | 0 |
| Git/secret inspection | no whitespace or sensitive-pattern findings; no historical tests/migrations changed | 0 |

No warnings or skipped tests were reported in final successful runs. Earlier test construction produced one synthetic HS384 key-length warning; using an appropriately sized synthetic signing key removed it. A negative issuer-type case initially failed in PyJWT's encoder before reaching validation; the supported PyJWS byte-payload encoder now constructs that test credential, preserving the rejection assertion. Initial configuration and service tests failed with missing-module errors before implementation; subsequent targeted runs passed. Early lint/import/format failures were corrected only in current-phase files. No tests were weakened.

Ordinary backend prefix: `docker compose -f compose.yml -f compose.test.yml run --rm --no-deps -v "$PWD/backend:/app:ro" backend`, followed by `uv run --no-sync` and one of:

```sh
pytest -q -p no:cacheprovider
pytest tests/users tests/integration -q -p no:cacheprovider
pytest tests/test_jwt_contract.py tests/test_foundation_configuration.py -q -p no:cacheprovider
ruff check --no-cache .
ruff format --check --no-cache .
python manage.py check
python manage.py makemigrations --check --dry-run
```

Independent least-privilege runner prefix: `docker compose -p wms-foundation-e2e -f compose.e2e.yml run --rm --no-deps -e DJANGO_SETTINGS_MODULE=config.test_settings backend-e2e`, followed by `uv run --no-sync` and:

```sh
pytest -m "not e2e" -q -p no:cacheprovider
pytest -m unit -q -p no:cacheprovider
pytest -m integration -q -p no:cacheprovider
pytest -m concurrency -q -p no:cacheprovider
pytest tests/test_foundation_migrations.py -q -p no:cacheprovider
pytest tests/test_foundation_transactions.py -q -p no:cacheprovider -k competing
pytest --collect-only -q -p no:cacheprovider
pytest --collect-only -q -p no:cacheprovider -m "(e2e)"
```

The competing-revocations invocation ran five consecutive times on final code, without concurrent test runners sharing its database. E2E uses `docker compose -p wms-foundation-e2e -f compose.e2e.yml run --rm --use-aliases backend-e2e`, whose command explicitly selects `-m e2e` and Live Server port 8081. The default suite also passed with Selenium stopped. All 132 accepted test cases and their assertions are unchanged.

The Browser E2E workflow is prepared locally; no remote CI was triggered. Existing backend CI only adds the explicit isolated settings module, preserving all prior steps; frontend CI is unchanged. Local frontend checks were not run on the below-baseline Node 20 runtime. Configuration/HTTP foundation evidence does not establish real HTTPS, Secure refresh-cookie behavior, CSRF request enforcement, immediate HTTP revocation, replay/rotation or any deferred AUTH endpoint scenario.


## Batch A — authoritative scope and current evidence

Phase 2.2.0 remains incomplete and unaccepted per owner instruction. Earlier whole-phase coverage/results describe pre-existing work; this delivery makes no acceptance claim for other batches. Baseline on the verified independent PostgreSQL service: 215 passed, 2 browser tests deselected (12.07s). New Batch A RED command: `pytest tests/test_batch_a.py -q -p no:cacheprovider --tb=short` produced 13 failed/6 passed (0.32s). Two failures were incorrect newly written pre-cutoff expectations and were corrected: exact integer expiry is still valid one microsecond before cutoff. The valid RED cases identified unsafe config, a naive clock and absent preparation/persistence primitives. No existing test was weakened. Remaining already-green checks were preserved, not deliberately broken.

GREEN command `pytest tests/test_batch_a.py tests/test_jwt_contract.py tests/test_auth_foundation.py -q -p no:cacheprovider --tb=short`: 67 passed (0.35s). Expanded targeted suite including test_foundation_configuration.py: 97 passed (0.80s). Refactor organized imports/formatting, bounded JTI collision handling and retained existing expiry arithmetic. Full post-refactor non-browser regression: 261 passed, 2 deselected (16.88s), no reported warnings/skips. Original 150-test selection and final quality checks are recorded in the chat delivery report. All commands used uv run --no-sync through the verified test Compose prefix with --no-deps, a read-only backend mount, disabled bytecode and pytest cache. No test routing to development or production occurred.

### FND-001–021 — Batch A coverage (paths relative to backend/tests)

| ID | Test reference / parameters | Layer | Status / actual result |
|---|---|---|---|
| FND-001 | `test_jwt_contract.py::test_jwt_configuration; test_bad_signature_algorithm` | Unit/configuration | COVERED / PASS |
| FND-002 | `test_jwt_contract.py::test_jwt_configuration` | Unit/configuration | COVERED / PASS |
| FND-003 | `test_jwt_contract.py::test_jwt_configuration` | Unit/configuration | COVERED / PASS |
| FND-004 | `test_jwt_contract.py::test_unsafe_configuration; test_batch_a.py::test_production_settings_fail_closed_without_test_fallback[django-key]` | Unit/configuration | COVERED / PASS |
| FND-005 | `test_batch_a.py::test_configuration_rejects_unsafe_inputs; test_production_settings_fail_closed_without_test_fallback[each setting/test-key/django-key]` | Unit/configuration | COVERED / PASS |
| FND-006 | `test_jwt_contract.py::test_valid_strict_claims; test_invalid_claims[iss-wrong]` | Unit/configuration | COVERED / PASS |
| FND-007 | `test_jwt_contract.py::test_valid_strict_claims; test_invalid_claims[aud-wrong/list]` | Unit/configuration | COVERED / PASS |
| FND-008 | `test_jwt_contract.py::test_bad_signature_algorithm; test_tampered_payload_rejected` | Unit/configuration | COVERED / PASS |
| FND-009 | `test_jwt_contract.py::test_bad_signature_algorithm[HS384]` | Unit/configuration | COVERED / PASS |
| FND-010 | `test_jwt_contract.py::test_required_claims[all eight]` | Unit/configuration | COVERED / PASS |
| FND-011 | `test_jwt_contract.py::test_invalid_claims; test_batch_a.py::test_invalid_claims_have_no_database_side_effects; test_validation_rejects_naive_clock` | Unit + zero-query PostgreSQL check | COVERED / PASS |
| FND-012 | `test_jwt_contract.py::test_token_types_not_interchangeable[both directions]` | Unit/configuration | COVERED / PASS |
| FND-013 | `test_batch_a.py::test_preparation_is_pure_and_omits_sensitive_claims` | Unit/configuration | COVERED / PASS |
| FND-014 | `test_auth_foundation.py::test_normal_lifetimes; test_batch_a.py::test_preparation_is_pure_and_omits_sensitive_claims` | Unit/configuration | COVERED / PASS |
| FND-015 | `test_auth_foundation.py::test_normal_lifetimes; test_batch_a.py::test_preparation_is_pure_and_omits_sensitive_claims` | Unit/configuration | COVERED / PASS |
| FND-016 | `test_auth_foundation.py::test_expiry_caps_and_rounds_down` | Unit/configuration | COVERED / PASS |
| FND-017 | `test_auth_foundation.py::test_absolute_deadline_caps_both_tokens` | Unit/configuration | COVERED / PASS |
| FND-018 | `test_auth_foundation.py::test_absolute_deadline_caps_both_tokens` | Unit/configuration | COVERED / PASS |
| FND-019 | `test_batch_a.py::test_exact_cutoff_and_previous_numericdate[sliding]` | Unit/configuration | COVERED / PASS |
| FND-020 | `test_batch_a.py::test_exact_cutoff_and_previous_numericdate[absolute]` | Unit/configuration | COVERED / PASS |
| FND-021 | `test_auth_foundation.py::test_rejects_rounding_to_expired_at_issuance; test_batch_a.py::test_preparation_is_pure_and_omits_sensitive_claims; test_zero_leeway_expiry_and_issued_at[both types]` | Unit/configuration | COVERED / PASS |

Additional Batch A integration tests in test_batch_a.py verify final signed refresh/user/JTI/expiry/created_at persistence, no last_login update, atomic rollback, explicit transaction requirement, rejection of mismatched prepared metadata and normal Simple JWT blacklisted-token rejection. `test_blacklist_migration_graph` verifies the installed graph dependency on users.0001_initial and installed blacklist leaf 0013. It does not rewrite migrations or claim new fresh/upgrade migration-path evidence. Private helper tests use synthetic material/users and no session orchestration. Integration of the primitives with locked transactional session creation, session-row/JTI authority and multi-record failure/concurrency guarantees is explicitly deferred to Batch B; pre-existing services remain untouched.

No Batch C/D or E2E work is delivered here. E2E-F01–09 and broader FND/AUTH statuses are not re-accepted by this batch. Normal URLConf/schema checks verify no auth/default Simple JWT routes in DEBUG true or false. Real HTTP auth, replay, rotation, CSRF/cookies and HTTPS remain deferred. The full AUTH backlog and all existing business/user decisions above remain preserved.


## Targeted remediation — REV-001 and REV-002 (current record)

Earlier 215/261 counts and readiness statements are historical snapshots. Fresh baseline for this task: 261 passed, 2 deselected (12.04s); existing Batch A + services: 59 passed (0.70s). All prior tests remain unchanged.

RED: `pytest tests/test_targeted_remediation.py -q -p no:cacheprovider --tb=short` produced 12 failed, 16 passed (0.54s). Failures demonstrated single/all fractional revocation failure, failure before the intended blacklist fault, zero canonical-primitive calls, accepted corrupt prepared material and missing bounded JTI collision handling in the actual creation path. Existing valid negative and terminal-boundary cases already passed; no artificial failure was introduced.

GREEN: the new module plus existing session-service and Batch A tests produced 87 passed (1.00s). `services.py` now has only a compatibility delegation wrapper for issuance; signing/persistence belong exclusively to the tested Batch A primitives. Revocation verifies server-selected stored material at trusted persisted issuance time and binds it back to owner/sid/JTI/iat/exp/session metadata. Authentication validation at the actual current clock remains unchanged, with zero leeway. No token/session lifetime or state rule changed. A writable mount was used only for formatting the two authorized files after a read-only formatting attempt was rejected; no other code was formatted.

| Requirement | New actual regression reference (test_targeted_remediation.py) | Layer / status |
|---|---|---|
| REV-001; FND-021/041 | test_revocation_and_authentication_boundaries [9 fractional/whole-second cases] | PostgreSQL integration / PASS |
| REV-001; FND-045/046 | test_all_revocation_fractional_interval_isolation | PostgreSQL integration / PASS |
| Integrity and ownership failure; FND-048 | test_revocation_integrity_failure_rolls_back_all [missing/owner/expiry/created/malformed/signature/sid/jti/claim_exp] | PostgreSQL integration / PASS |
| Later blacklist failure; FND-048 | test_fractional_blacklist_failure_is_atomic | PostgreSQL integration / PASS |
| REV-002; FND-035/050–054 | test_create_uses_canonical_primitives | PostgreSQL integration / PASS |
| REV-002; FND-047 | test_creation_faults_use_canonical_path_and_rollback [prepare/sign/persist/metadata/invalid] | PostgreSQL integration / PASS |
| REV-002; distinct JTI | test_real_creation_bounded_jti_collision [recoverable/permanent] | PostgreSQL integration / PASS |

Boundary cases include immediately before/at/after JWT expiry and exact session expiry. Still-live sessions can be revoked while authentication rejects their expired refresh. At/after session expiry revocation does not fabricate a new revocation or revive history. Repeated revocation preserves first metadata. Wrong-signature, malformed and misbound stored tokens do not affect unrelated sessions. All-session failure on the second blacklist write leaves no partial persisted state.

No existing test file, applied migration, dependency, Docker or CI configuration was modified by this remediation. AUTH HTTP scenarios remain deferred; no endpoint, rotation/replay, limits, lifecycle hooks or Phase 2.2.1 work was added. All commands use the verified independent wms-foundation-e2e PostgreSQL environment with a read-only source mount unless explicitly formatting the authorized files.

Final targeted-remediation verification:

| Check | Actual result | Exit |
|---|---|---|
| Complete non-E2E suite | 289 passed, 2 deselected (13.85s) | 0 |
| Historical regression | 132 passed (11.32s) | 0 |
| Original Batch A module | 46 passed (0.68s) | 0 |
| New remediation + services + dedicated migrations | 43 passed (0.51s) | 0 |
| Critical concurrency runs 1–5 | 4 passed, 2 deselected each (0.34/0.33/0.33/0.32/0.50s) | 0 each |
| Real Chrome E2E | 2 passed, 289 deselected (12.44s), Chrome/driver 143.0.7499.169 | 0 |
| Default / explicit E2E collection | 289/291 and 2/291 selected respectively | 0 |
| Ruff lint / format | all passed; 46 files already formatted | 0 |
| Django / migration consistency | no issues / no changes detected | 0 |
| Git diff and scoped secret-pattern check | passed | 0 |

No final test failures, skips or warnings were reported. The count rose from 261 to 289 solely because the new remediation module adds 28 cases. Earlier verification remains historical. Current status: remediation complete, independent re-review and owner acceptance pending. This is not formal phase acceptance.

All verification used the already verified standalone isolated environment. Command prefix:

```sh
docker compose -p wms-foundation-e2e -f compose.e2e.yml run --rm --no-deps \
  -e DJANGO_SETTINGS_MODULE=config.test_settings backend-e2e
```

Commands after that prefix, each through `uv run --no-sync`:

```sh
pytest -q -p no:cacheprovider
pytest tests/test_batch_a.py tests/test_session_services.py -q -p no:cacheprovider
pytest tests/test_targeted_remediation.py -q -p no:cacheprovider --tb=short
pytest tests/test_targeted_remediation.py tests/test_session_services.py tests/test_batch_a.py -q -p no:cacheprovider --tb=short
pytest tests/users tests/integration -q -p no:cacheprovider
pytest tests/test_batch_a.py -q -p no:cacheprovider
pytest tests/test_targeted_remediation.py tests/test_foundation_migrations.py tests/test_session_services.py -q -p no:cacheprovider
pytest tests/test_foundation_transactions.py -q -p no:cacheprovider -k competing
pytest --collect-only -q -p no:cacheprovider
pytest --collect-only -q -p no:cacheprovider -m e2e
ruff check --no-cache .
ruff format --check --no-cache .
python manage.py check
python manage.py makemigrations --check --dry-run
```

The competing-revocations selection ran five consecutive times. The actual browser command was `docker compose -p wms-foundation-e2e -f compose.e2e.yml run --rm --use-aliases backend-e2e`. No remote workflow was triggered. Development migration 0003 remains unauthorized and unapplied by this task.


## Phase 2.2.1 — CSRF initialization (current status)

Phase 2.2.0 is owner-ACCEPTED at `bf6e9d3112ca63f634243ad3525b759daa42191a`; earlier pending-foundation statements are historical. Phase 2.2.1 received a conditional independent pass. Targeted remediation is implemented and awaits independent re-review and owner acceptance. Phase 2.2.2 and later remain PLANNED. No development authentication migration is applied by this task.

### Approved CSRF decisions — CD-01–10

| ID | Confirmed contract |
|---|---|
| CD-01 | GET /api/v1/auth/csrf/ returns 200. |
| CD-02 | csrf_token is Django's masked token, never raw cookie secret. |
| CD-03 | AllowAny, no view authentication; global defaults unchanged. |
| CD-04 | csrftoken: HttpOnly, production Secure, Lax, /, host-only; explicit HTTP tests may disable Secure. |
| CD-05 | Preserve effective age 31449600 seconds. |
| CD-06 | Never cache; preserve Vary: Cookie and other values. |
| CD-07 | Reuse valid secret, remask each GET; login rotation deferred. |
| CD-08 | Genuinely protected, side-effect-free POST probe only in test URLConf. |
| CD-09 | CSRF-001–024 traceability below; existing regression IDs preserved. |
| CD-10 | Only 2.2.1; no new dependencies/migrations/other auth routes/React work. |

### CSRF traceability

References are under backend/tests. API tests use real middleware and PostgreSQL state fingerprints. The original inline bool assertions leaked inert operands under pytest rewriting. The targeted remediation below precomputes sensitive outcomes before assertions. Browser tests use genuine Chrome and automatic cookie transport.

| ID | Test reference | Assertion / layer |
|---|---|---|
| CSRF-001 | test_csrf_api::test_bootstrap_contract_and_no_writes[absent] | Anonymous exact GET, 200; API |
| CSRF-002 | same [absent, malformed, invalid, expired, valid] | Exact nonempty masked JSON, content type; API |
| CSRF-003 | same | Only csrftoken set, state preserved; API |
| CSRF-004 | test_probe_pairing_and_reinitialization | Masked versus secret and actual matching POST (also contract/browser tests); API |
| CSRF-005 | test_probe_pairing_and_reinitialization[valid] | Repeated GET preserves secret; API |
| CSRF-006 | test_probe_pairing_and_reinitialization | Both masked values succeed; missing/wrong header/cookie fail; API |
| CSRF-007 | same [malformed] | Invalid cookie reinitialized, usable pair; API |
| CSRF-008 | same | Cookie deletion generates independent secret; old token fails, new succeeds; API |
| CSRF-009 | test_bootstrap_contract_and_no_writes[malformed/invalid/expired/valid] | Public success, fail on JWT invocation, no auth side effects; API |
| CSRF-010 | same | AuthSession snapshot unchanged; PostgreSQL |
| CSRF-011 | same | Outstanding/Blacklist snapshots unchanged; PostgreSQL |
| CSRF-012 | same | All User fields/password fingerprints and Django sessions unchanged; PostgreSQL |
| CSRF-013 | same | All required cache directives and immediate Expires; API |
| CSRF-014 | same | Vary Cookie and Origin retained; API |
| CSRF-015 | test_cookie_policy[False] | Actual HTTP cookie flags/name/age/domain/path; API |
| CSRF-016 | test_cookie_policy[True]; test_schema_and_production_settings; test_csrf_production::test_production_cookie[false,true] | Actual Secure response and production/test setting separation; API/config, not HTTPS |
| CSRF-017 | test_methods[post/put/patch/delete/head/options]; test_error_contract[post,put,patch,delete,get × zh-hans,en,fr] | Stable 405/406 code and translated detail, safe HEAD/OPTIONS, seeded state unchanged; API |
| CSRF-018 | test_schema_and_production_settings; test_foundation_configuration::test_normal_url_schema_isolation[False/True] | Sole public auth GET, required string fields for 200 and 406, no-auth schema, absent harness/probe/future routes; API/config |
| CSRF-019 | e2e/test_csrf::test_browser_csrf_transport_and_pairing | User click, real GET status 200; Chrome |
| CSRF-020 | same | WebDriver cookie exists; protected POST proves automatic sending; Chrome |
| CSRF-021 | same | Positive cookie presence/HttpOnly plus JS invisibility; Chrome |
| CSRF-022 | same | JS parses masked JSON in memory, differs from cookie, usable POST; Chrome |
| CSRF-023 | e2e/test_csrf::test_independent_browser_csrf_secrets | Two drivers, independent cookies, own pairs succeed/both cross-token directions fail; Chrome |
| CSRF-024 | both new browser tests | Correct/missing/wrong/cross-token/missing-cookie and earlier and newer masks in each browser after repeat GET; Chrome |

Supplementary `test_cors_remains_restricted` verifies allowed/denied origins and preflight without broadening policy. Probe pairing also rejects an untrusted Origin and fingerprints state. AUTH-066 is COVERED by real initialization and usable cookie/token pairing. AUTH-070 is PARTIALLY COVERED by test-only mismatch evidence; real auth-route enforcement remains deferred. AUTH-067 → 2.2.2, AUTH-068 → 2.2.4, AUTH-069 → 2.2.5. AUTH-061–065 describe refresh cookies and gain no coverage here. All other AUTH scenarios retain their original meaning and deferred phases; earlier AUTH-066 deferred row is historical. FND-001–069 and E2E-F01–09 remain regression targets.

The only accepted-test expectation adjustment permits exactly CSRF as the public auth path and adds probe exclusion; all future/default token routes remain rejected. No Phase 2.1 tests changed.

### Phase 2.2.1 execution evidence before targeted remediation

All 24 CSRF scenarios in the table above are COVERED / PASS on final API/browser code. The API module adds 19 cases; browser module adds two. Collection is 312 total: 308 non-E2E (289 accepted + 19 new) and 4 E2E (2 accepted + 2 new). No skipped cases or warnings were reported in successful runs.

Non-E2E prefix: `docker compose -p wms-foundation-e2e -f compose.e2e.yml run --rm --no-deps -e DJANGO_SETTINGS_MODULE=config.test_settings backend-e2e uv run --no-sync`. Commands after the prefix:

```sh
pytest tests/test_csrf_api.py -q -p no:cacheprovider
pytest -q -p no:cacheprovider
pytest tests/users tests/integration -q -p no:cacheprovider
pytest tests/test_batch_a.py tests/test_targeted_remediation.py -q -p no:cacheprovider
pytest tests/test_foundation_transactions.py -k competing -q -p no:cacheprovider
pytest tests/test_foundation_configuration.py tests/test_csrf_api.py -q -p no:cacheprovider
pytest --collect-only -q -p no:cacheprovider
pytest --collect-only -q -p no:cacheprovider -m e2e
ruff check --no-cache .
ruff format --check --no-cache .
python manage.py check
python manage.py makemigrations --check --dry-run
```

Actual results: targeted 19 passed (0.95s); full 308 passed, 4 deselected (12.87s); historical 132 passed (12.52s); Batch A/remediation 74 passed (1.17s); four critical concurrency scenarios repeated five times: 4 passed, 2 deselected each (0.33/0.33/0.33/0.34/0.31s). Final URL/schema/API selection: 22 passed (0.91s). Default collection: 308/312 (4 deselected, 0.36s); E2E collection: 4/312 (308 deselected, 0.34s). Final Ruff lint/format (50 files) and Django/migration checks exited 0; no model changes detected.

Actual browser command: `docker compose -p wms-foundation-e2e -f compose.e2e.yml run --rm --use-aliases backend-e2e`. Final result: 4 passed, 308 deselected (17.87s), exit 0. Chrome/driver 143.0.7499.169, Selenium 4.39.0, pinned image unchanged, amd64 on ARM64. Grid slots empty afterward. Network internal, DB tmpfs, no published browser/DB ports, e2e_runner NOSUPERUSER/CREATEDB and actual pytest database test_wms_test verified.

Baseline: non-E2E 289 passed (14.19s), historical 132 (12.67s), Batch A/remediation 74 (0.89s), static checks passed. An accidental overlapping baseline browser invocation caused test database creation contention (2 errors, exit 1); rerunning serially passed both accepted browser cases (9.30s). All subsequent DB suites ran serially. API RED: 17 failures (0.87s), missing route/schema. Browser RED: 2 failures (5.93s), missing harness controls. Initial GREEN: 20 API/isolation passes (0.91s), 4 browser passes (16.89s). Two CORS cases were added afterward. A read-only formatting attempt failed without modifying files; stdin-based formatting retained read-only container mounts. Lint caught one remaining long test line; corrected before final checks. No accepted assertion was weakened except the explicitly authorized route expectation.

HTTP-only evidence does not establish real HTTPS, Secure-cookie transport, future Login/Refresh/Logout enforcement or login secret rotation. No remote CI, development DB operation, new migration, dependency/infrastructure change or Git staging/commit/push occurred. Independent review and owner acceptance remain required.

Final isolation check after stopping Selenium: default pytest passed 308 cases, 4 deselected (13.24s, exit 0); explicit `pytest -m e2e -q -p no:cacheprovider --tb=no` under config.test_settings produced 4 setup errors, 308 deselected (0.88s, exit 1 expected). This proves visible missing-configuration failure, not a browser-availability success. Both test services were returned to stopped state without deleting volumes. Final scoped secret-pattern scan and git diff --check passed; index remained empty.

## Targeted CSRF remediation

The initial independent review conditionally passed Phase 2.2.1 with two blocking MEDIUM findings. CSRF-REV-001 and CSRF-REV-002 have implementation fixes awaiting independent re-review. Owner acceptance remains pending. Earlier test counts describe the pre-remediation implementation.

CRD-01 requires controlled pytest failure reports without sensitive operands. CRD-02 keeps raw HttpOnly cookie values out of page JavaScript. CRD-03 specifies `method_not_allowed` for JSON-negotiated 405 and `not_acceptable` for GET 406. CRD-04 confines serialization to CSRFView. CRD-05 requires ENH-01–05 below. CRD-06 requires TDD, full regressions and separate independent review before acceptance.

### Permanent evidence

All references below are under backend/tests. The CSRF-001–024 table above uses the current test references. API tests generate real HTTP responses through Django middleware. The isolated production-settings children start with a synthetic environment, an allowlisted test database route and a blocked PostgreSQL connection. They verify config.settings, absence of config.test_settings, normal URLs and actual Set-Cookie attributes even with DEBUG enabled. This provides header evidence only.

| ID | Test reference and parameters | Verified behavior |
|---|---|---|
| REM-CSRF-01 | test_csrf_diagnostics.py::test_failure_output[normal,ci,grid] | API mask inequality, reuse equality and replacement inequality use precomputed outcomes. |
| REM-CSRF-02 | Same three modes | Browser mask, independence and repeat-cookie comparisons fail safely on inert operands and pass their positive controls. |
| REM-CSRF-03 | test_csrf_diagnostics.py::test_cookie_never_passed_to_page and e2e/test_csrf.py::initialize | During initialization the instrumented driver checks both synchronous and asynchronous script arguments for an inert cookie marker. Real Chrome verifies cookie presence, HttpOnly, document.cookie invisibility and masking. |
| REM-CSRF-04 | test_failure_output and test_csrf_api.py::test_bootstrap_contract_and_no_writes[absent,malformed,invalid,expired,valid] | Captured failure reports omit markers. Normal bootstrap log checks cover mask and secret. JWT invocation fails the test. |
| REM-CSRF-05 | test_csrf_api.py::test_error_contract[post,put,patch,delete × zh-hans,en,fr] | All 12 responses have status 405, method_not_allowed, native localized detail, Allow and JSON. |
| REM-CSRF-06 | test_error_contract[get × zh-hans,en,fr] | Unsupported XML negotiation returns JSON 406, not_acceptable and localized detail. |
| REM-CSRF-07 | test_error_contract, test_bootstrap_contract_and_no_writes, test_methods, test_cors_remains_restricted | Exact body fields, no error cookies, seeded state unchanged, cache and origin controls preserved. |
| REM-CSRF-08 | e2e/test_csrf.py::test_independent_browser_csrf_secrets | ENH-01. Two sessions and secrets, own pairs 200, foreign masks 403 in both directions. |
| REM-CSRF-09 | test_csrf_production.py::test_production_cookie[false,true] | ENH-02. Real production-like Secure cookie contrasted with explicit test HTTP behavior. |
| REM-CSRF-10 | test_csrf_api.py::test_snapshot_detects_update, test_methods, test_error_contract, test_probe_pairing_and_reinitialization | ENH-03. Seeded User, active and revoked sessions, outstanding and blacklisted records, Django session. Full-row fingerprints detect a last_login mutation and its rollback. |
| REM-CSRF-11 | test_csrf_api.py::test_schema_and_production_settings[False,True] and test_foundation_configuration.py::test_normal_url_schema_isolation[False,True] | ENH-04. Resolved GET schema requires string csrf_token on 200 and string code/detail on 406. Unsupported methods and test routes stay unpublished. |
| REM-CSRF-12 | e2e/test_csrf.py::test_independent_browser_csrf_secrets and test_browser_csrf_transport_and_pairing | ENH-05. Each browser retains its secret, obtains a distinct mask and successfully submits both masks after repeat GET. Missing, wrong, foreign and missing-cookie controls remain negative. |

The marker test extracts comparison statements from actual callers and runs child pytest processes in temporary directories. Each child must exit 1 with six intentional assertion failures and six successful controls. The parent checks failure identities and captured stdout/stderr without printing them. Test modes are default, `-v` and `-v -s` with cache disabled and third-party plugin autoload disabled in the child. These checks do not guarantee redaction under --showlocals, debugger dumps, arbitrary plugins or verbose WebDriver wire logging. Keep credential-bearing inputs out of those modes.

The 405/406 cases activate each language with translation.override and compare rendered detail with the installed DRF exception. No request-language selection policy was added. GET 406 is documented in OpenAPI. The 405 contract is documented in api-design.md without publishing unsupported operations.

AUTH-066 remains covered. AUTH-070 remains partial, limited to a protected test-only Django view. AUTH-061–065 and AUTH-067–069 retain their original deferrals. Real HTTPS, login rotation, future unsafe DRF endpoint CSRF enforcement and refresh behavior remain unverified here.

### Verification from the owner-approved 18-file starting tree

The checkout already contained both implementations, all ENH-01–05 tests and the two additional diagnostic modules. The owner authorized verification and gap fixes from that tree. The 16-file snapshot, its original RED sequence and the historical 308-case run were unavailable for reproduction. Initial selection yielded 36 API passes (5.32s), 331 default passes with Selenium stopped (22.69s) and four Chrome passes (22.26s). Collection selected 331 and 4 of 335 in 0.40s and 0.46s respectively.

Temporary process-only controls exercised the failure paths without modifying application files. Replacing the extracted comparisons with inline bool assertions exposed inert operands in all three captured modes. Inheriting APIView.handle_exception directly left the code missing in all 15 cases after the status, localized detail, header, cookie and state checks passed. These were reconstructed controls, not historical checkout results.

The original mock exhausted its fixed responses on an extra synchronous call and let a simulated asynchronous cookie transfer pass. The revised mock responds by script and checks both call histories. The rewritten child tests now also cover the initial browser mask comparison. After refactoring, injected synchronous and asynchronous transfers each failed the intended assertion (exit 1, 1.46s and 1.40s). Inline comparisons failed three outer checks for marker disclosure (exit 1, 2.86s). Native DRF responses failed all 15 code checks (exit 1, 3.63s). These controls used isolated Python processes running pytest with -q -p no:cacheprovider --tb=short, selecting test_cookie_never_passed_to_page, test_failure_output or test_error_contract. No real credentials were used in failure comparisons.

Final serial verification used the non-E2E prefix above with `-T` after `--no-deps`. For pytest rows append `-q -p no:cacheprovider`. Times are pytest durations or wall time for tools. Both collection lists matched the starting node IDs exactly. No skips or warnings were reported.

| Command after prefix | Outcome | Seconds | Exit |
|---|---|---|---|
| pytest tests/test_csrf_diagnostics.py tests/test_csrf_production.py | 6 passed | 3.93 | 0 |
| pytest tests/test_csrf_api.py | 36 passed | 4.25 | 0 |
| pytest | 331 passed, 4 deselected, Selenium stopped | 19.78 | 0 |
| pytest tests/users tests/integration | 132 passed | 11.43 | 0 |
| pytest tests/test_batch_a.py | 46 passed | 0.79 | 0 |
| pytest tests/test_targeted_remediation.py | 28 passed | 0.41 | 0 |
| pytest tests/test_foundation_configuration.py tests/test_csrf_api.py | 39 passed | 3.95 | 0 |
| pytest tests/test_foundation_migrations.py tests/test_session_services.py | 15 passed | 0.38 | 0 |
| pytest tests/test_foundation_transactions.py -k competing | Five runs, each 4 passed and 2 deselected | 0.34 / 0.37 / 0.36 / 0.58 / 0.39 | 0 each |
| pytest --collect-only | 331 selected, 4 deselected | 0.39 | 0 |
| pytest --collect-only -m e2e | 4 selected, 331 deselected | 0.36 | 0 |
| pytest -m e2e --tb=short | 4 expected setup errors from explicit isolated settings guard, 331 deselected | 0.94 | 1 |
| ruff check --no-cache . | Passed | 0.83 | 0 |
| ruff format --check --no-cache . | 52 formatted | 0.62 | 0 |
| python manage.py check | No issues | 1.58 | 0 |
| python manage.py makemigrations --check --dry-run | No changes | 1.68 | 0 |

The actual browser command above passed all four cases (331 deselected, 22.88s, exit 0). Both WebDriver slots were free afterward. Chrome and ChromeDriver were 143.0.7499.169 on the pinned amd64 Selenium image running on ARM64. PostgreSQL 17.12 used tmpfs on the standalone internal network. The browser infrastructure test confirmed test_wms_test and the restricted e2e_runner role. Both services returned to stopped state. HTTP evidence only. Independent re-review and owner acceptance remain pending.
