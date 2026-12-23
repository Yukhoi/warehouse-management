# Phase 1 初始化（macOS）
仅文档方案，命令未在用户机器执行。

1. 安装 Git、Docker Desktop、uv、Node 24 LTS；检查 git --version、docker compose version、uv --version、node -v、npm -v。
2. 将文档包解压至 warehouse-management，进入目录执行 git init -b main。
3. mkdir -p backend frontend infrastructure/nginx .github/workflows；cd backend；uv init --bare --python 3.13；uv add "django>=5.2,<5.3" djangorestframework "psycopg[binary]" django-filter django-cors-headers drf-spectacular djangorestframework-simplejwt gunicorn；uv add --dev pytest pytest-django ruff factory-boy；uv run django-admin startproject config .
4. mkdir -p apps/users；touch apps/__init__.py；uv run python manage.py startapp users apps/users。将 UsersConfig.name 改为 apps.users；创建继承 AbstractUser 的 UUID User、role、display_name、preferred_language；配置 INSTALLED_APPS、AUTH_USER_MODEL="users.User"。先完成此步骤再迁移。ADMIN 与 is_superuser/is_staff 的创建及同步需明确；建议自定义 manager 的 create_superuser 强制 ADMIN。
5. 配置 settings：环境变量读取数据库、SECRET_KEY、DEBUG、ALLOWED_HOSTS；TIME_ZONE=Europe/Paris、USE_TZ=True；DRF schema、CORS 开发白名单。测试环境显式指向独立测试数据库。
6. 根目录 npm create vite@latest frontend -- --template react-ts（frontend 为空）；cd frontend；npm install；npm install antd react-router-dom @tanstack/react-query axios zustand dayjs i18next react-i18next；npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom prettier @playwright/test。
7. 根目录建立 compose.yml、compose.test.yml、backend/Dockerfile、frontend/Dockerfile、.env.example、.gitignore。开发服务 postgres:17、backend:8000、frontend:5173；独立测试 postgres:17 映射5433。容器内数据库地址使用服务名和5432，宿主机使用 localhost 与映射端口。数据库持久卷、健康检查、仅本机端口绑定。禁止生产使用开发密码。
8. docker compose up -d postgres；docker compose run --rm backend uv run python manage.py makemigrations users；docker compose run --rm backend uv run python manage.py migrate；docker compose up --build。实际服务名以 compose 为准。
9. 实现 /api/v1/health/（数据库连通性）、/api/v1/schema/、/api/v1/docs/；开发环境验证 curl http://localhost:8000/api/v1/health/ 和 http://localhost:5173。
10. 配置 pytest、Ruff、Vitest、ESLint、Prettier、GitHub Actions；CI 使用独立 PostgreSQL，执行迁移检查及测试。提交锁文件及迁移文件，不提交 .env。
11. 验收：四服务可运行、Custom User 迁移成功、ADMIN 可创建、健康检查和 Swagger 可用、测试与 lint/typecheck 通过、README 记录实际命令。之后才进入 Users 业务模块。

## Phase 2.1 clarification
The preceding section is the original unexecuted Phase 0 plan, not an instruction to reinitialize this repository. Phase 1 code, UUID User, migration 0001, lock files, Docker services and CI workflows now exist. Owner-confirmed UD-01–UD-07 supersede tentative role/flag guidance in step 4: ordinary ADMIN has neither Django privilege; superusers must have ADMIN and both privileges. Ordinary users require explicit roles. See README for the actual test commands and database-design.md for the additive Phase 2.1 migration. Do not apply new development migrations automatically.

## Phase 2.2.0 observed environment and limitations

Verified local ARM64; Docker client/server 28.5.2, Compose 2.40.3; Docker provides 10 CPUs and about 7.65 GiB RAM. Host Python 3.14.3, uv 0.13.13, Node 20.20.1/npm 11.15.0 respond successfully; Node is below the project's Node 24 baseline. Backend container Python 3.13.18, Django 5.2.20, DRF 3.18.3, Simple JWT 5.5.1, psycopg 3.3.9, pytest 9.2.0, pytest-django 4.14.0, Ruff 0.17.6; PostgreSQL 17.12/aarch64. No unrelated runtime repairs were made.

Test routing independently verified as postgres-test:5432/wms_test (172.25.0.3); development is separate container/IP 172.25.0.2 with a different volume. pytest derives test_wms_test. Both servers currently share the base Compose network; the test account is superuser. Future E2E must use an independent network and credentials. Use --no-deps because merged backend dependencies include development postgres. Never dump unredacted Compose configuration.

Selenium 4.39.0 is dev-only and locked. Pinned image selenium/standalone-chrome:4.39.0-20251212 (index digest sha256:57bc98a9023c2189459dfaa0b4f127300007ef70d7dba3444c837338c468dba4) has amd64 support only; amd64 emulation ran Chrome/driver 143.0.7499.169 and rendered about:blank. This direct network-disabled smoke emitted DBus/GPU initialization errors but exited 0; it is not Remote WebDriver/E2E verification. No WebDriver port was published. Actual Selenium setup, isolated test settings, startup readiness, troubleshooting commands and HTTP harness remain unfinished; HTTPS is deferred to 2.2.8.

PLANNED production configuration requires independently provisioned random JWT_SIGNING_KEY with at least 256 bits entropy and explicit JWT_ISSUER/JWT_AUDIENCE; never reuse Django SECRET_KEY or silently generate a production key. No signing-key enforcement or cookie/CSRF configuration changes were implemented yet. Do not apply migration 0003 to development under this implementation authorization.


## Phase 2.2.0 continuation: verified setup supersedes unfinished notes above

Use `config.test_settings` only with the verified independent test database; compose.test.yml selects it explicitly and the backend CI uses the same module. Production `config.settings` requires an independent JWT_SIGNING_KEY (provision at least 32 cryptographically random bytes; hex encoding is recommended), JWT_ISSUER and JWT_AUDIENCE. Provision securely outside Git; never reuse Django SECRET_KEY or rely on process-generated keys. .env.example contains rejected placeholders only. Size/diversity checks reject obvious unsafe inputs but cannot prove real key entropy; randomness is a provisioning obligation.

`compose.e2e.yml` is standalone, with an internal project network, no published ports, PostgreSQL tmpfs, and dedicated NOSUPERUSER/NOCREATEROLE/CREATEDB runner. Synthetic credentials in this isolated configuration are test-only, never development/production credentials. Use the README build/up/run commands. The runner must use --use-aliases for Chrome to resolve backend-e2e; Live Server binds 0.0.0.0:8081. Do not merge this file with development Compose. `--no-deps` for ordinary regressions requires previously verified database readiness. Selenium is a locked dev dependency and was installed in the newly built test runner, not the development container.

Actual Remote WebDriver runs passed under amd64 emulation on ARM64 with Chrome/driver 143.0.7499.169. Readiness is bounded at 60s; browser session creation/DOM/JS/fetch/two-session isolation and failure-safe quit passed. Service logs in the actual remote runs had zero DBus/GPU warning lines; the earlier direct smoke warnings did not prevent these runs. Grid status after tests showed no leaked sessions. Do not disable browser security controls when troubleshooting. Inspect sanitized readiness/network/versions, not cookies or credentials. HTTP only: real HTTPS and Secure authentication-cookie behavior remain Phase 2.2.8 work.

Local Node 20.20.1/npm 11.15.0 respond but remain below the project's Node 24 baseline; no upgrade or frontend changes were made. Browser E2E workflow YAML and underlying local Docker/pytest commands were validated; no remote CI was triggered. Migration 0003 remains unapplied to development.


## Batch A signing configuration

Production config.settings loads JWT_SIGNING_KEY, JWT_ISSUER and JWT_AUDIENCE explicitly and fails with ImproperlyConfigured for missing/empty/unsafe input, a Django-key match, placeholder keys, whitespace-bearing keys, or the reserved test-only marker. Issuer/audience may not have surrounding whitespace. HS256, zero leeway, 15-minute access and 7-day refresh are fixed configuration contracts. Expected deployment identifiers are warehouse-management and warehouse-management-api. Existing .env.example uses rejected placeholders and documents secure provisioning; do not copy its key placeholder into deployment.

Provide a separate cryptographically random key containing at least 256 bits entropy (32 random bytes; 64 hexadecimal characters are recommended). Length/diversity checks cannot establish randomness; generation and secure provisioning remain operational obligations. Never print or commit generated keys. Explicit config.test_settings locally permits its reserved synthetic test-only key during settings import; production has no environment-controlled bypass and never falls back to that key. Fresh-process production tests verify rejection of missing settings, Django-key reuse and the test-only key.

Batch A introduced no deployment migration. Installed blacklist graph leaf is token_blacklist.0013_alter_blacklistedtoken_options_and_more; its initial migration depends on the configured User migration. The existing app/graph already supplies required tables, so no migration file or dependency rewrite was needed.
