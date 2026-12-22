# 架构
Modular Monolith + Monorepo。React → Nginx/HTTPS → DRF → services/selectors → ORM → PostgreSQL。

后端：Python 3.13、Django 5.2 LTS、DRF、Psycopg 3、uv、Simple JWT、django-filter、django-cors-headers、drf-spectacular、openpyxl、Django i18n、Ruff、pytest、pytest-django、factory-boy、Gunicorn。
前端：Node 24 LTS、React 19、TypeScript、Vite、Ant Design、React Router、TanStack Query、Axios、Zustand、Day.js、ECharts、react-i18next、openapi-typescript、Vitest、React Testing Library、Playwright、ESLint、Prettier。
基础设施：Docker Compose、Nginx、GitHub Actions、Let's Encrypt、pg_dump。版本兼容性初始化时验证并锁定。不引入 Redis、Celery、Kafka、Kubernetes。

## 模块
users、recipients、goods、deliveries（退货）、accounting（计费）、settlements、settings、audit、dashboard。每个 app 按需包含 models/services/selectors/serializers/views/permissions/filters/urls/admin/migrations。

## 并发
配送/退货 transaction.atomic + select_for_update 锁定货物；财务写入统一锁定送货人 User 行。锁顺序：货物（UUID 排序）→ 送货人（UUID 排序）→ 账目/结算。仅财务操作不得反向请求货物锁；自动流水编辑先确定货物并锁定后重新校验。幂等键唯一，同键不同请求返回冲突。Goods.version 防止过期编辑。价格快照及审计同事务写入。禁止通过 signals 隐式记账。
认证：短期 JWT、refresh 轮换与撤销；HttpOnly Cookie 方案须配 CSRF 防护；禁用用户后每次认证检查有效状态。
