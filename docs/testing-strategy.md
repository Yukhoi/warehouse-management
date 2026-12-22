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
