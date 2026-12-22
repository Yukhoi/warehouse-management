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
