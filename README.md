# Warehouse Management System
V1.0 · 2026-12-06

单组织、单仓库、多用户共享库存、配送及内部财务结算系统。中文、法语、英语。

技术基线：Python 3.13、Django 5.2 LTS、DRF、PostgreSQL 17、React 19、TypeScript、Vite、Node 24 LTS、Docker Compose。

已完成 Django/React 初始化。Phase 2.1 开发数据库迁移已完成，技术验证通过；Git commit、push、CI 验证及项目负责人最终验收待批准。Phase 2.2 尚未开始。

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
