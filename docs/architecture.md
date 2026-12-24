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

## Phase 2.2.0 implemented foundation

AuthSession remains in users. `tokens.py` implements deterministic bounded NumericDates and strict signed claims; `services.py` implements initial creation, reads/checks, one/all revocation. No new production views, serializers, routes or global authenticator were added. Future HTTP views must call services and require current session/user authority; cryptographic validation alone does not authenticate a session.

Configuration uses independent HS256 signing, explicit issuer/audience and zero leeway. Initial issuance uses supported AccessToken/RefreshToken constructors, customizes final claims before signing and only then creates the OutstandingToken. This avoids Simple JWT 5.5.1 for_user() persisting a pre-customized token. Current sid/user/JTI/expiry/representation consistency is tested. Installed blacklist verification precedes superclass checks; future replay classification must first establish verified, genuinely issued credentials without treating attacker claims as authority. No rotation/replay handling or verification bypass exists here.

Write locks follow User → UUID-ordered AuthSession → deterministic current token rows inside atomic transactions. Absolute cutoff has no extension API. Missing/inconsistent outstanding records fail closed. Allowlisted security events are registered with on_commit so outer rollbacks produce no success logs. Credential tables are unregistered from Admin; User remains unregistered. Raw refresh storage is sensitive.

Browser architecture: pytest → Remote WebDriver → Chrome Headless → isolated HTML harness → Django Live Server → ephemeral PostgreSQL. Only explicit config.e2e_settings loads test URLs. Browser storage isolation is not authentication isolation. Cross-tab/single-flight refresh belongs to Phase 2.5; HTTP/HTTPS integration is deferred.


## Batch A delivery boundary

The pre-existing implementation described above is unaccepted; this batch verifies only JWT configuration/claims/expiry and blacklist primitives. `validate_token` checks the HS256 signature, exact issuer/audience strings, all eight required claim names, canonical UUID strings, integer non-boolean NumericDates, type separation, and exact expiry with zero leeway. Its injected clock must be aware. Unknown claims are rejected to keep the issued payload minimal; validation makes no DB queries and does not establish live-session authentication.

`_prepare_initial_tokens` is a private pure initial-only primitive: matching initial timestamps and 7/30-day cutoffs are required; both final tokens are signed and validated, have distinct JTIs and minimal claims, and are hidden from the result repr. `_persist_prepared_refresh` requires an existing atomic transaction, verifies signed refresh identity/JTI/expiry against immutable prepared metadata, then persists that exact refresh representation. It neither locks users nor creates sessions. Batch B must integrate these primitives under the approved lock order/eligibility and outermost-commit rules; pre-existing services were not changed here. No rotation or replay classifier was added.

Simple JWT 5.5.1 constructors avoid the premature persistence performed by for_user(); TokenBackend.encode adds configured issuer/audience. set_exp truncates NumericDates and refresh.access_token inherits non-excluded claims; Batch A explicitly sets final expiries and identity before signing instead. CHECK_REVOKE_TOKEN remains false. BlacklistMixin.verify checks blacklist before superclass checks; future replay handling must establish authenticity and issued-token correlation safely, without using unverified claims as authority. No bypass is implemented.


## Targeted Phase 2.2.0 remediation — REV-001 / REV-002

This current entry supersedes the earlier Batch A integration-pending description. Session creation now delegates through the existing private compatibility helper to `_prepare_initial_tokens` and `_persist_prepared_refresh`. There is one signing/persistence implementation. The wrapper retains legitimate existing tests/callers and performs only expiry prechecking and delegation. User → AuthSession → token lock/transaction ordering is unchanged; no public issuance API was added.

Revocation distinguishes authentication from integrity checking of a trusted server-selected credential record. After user/session/token locks and lifecycle eligibility checks, the stored refresh is strictly verified at its persisted issuance instant. Its persisted owner, session UUID, current JTI, issued-at, expiration and issuance metadata must match the locked session. This permits blacklisting during the fractional interval after integer JWT expiry but before exact session expiry, without extending either deadline. Malformed signatures/claims or inconsistent records still fail closed and roll back all writes. This operation is confined to the internal revocation path, cannot authenticate a presented expired credential, and adds no allow-expired authentication option. `validate_token` and zero-leeway current-time expiry enforcement are unchanged.


## Phase 2.2.1 — CSRF initialization (current status)

Phase 2.2.0 is owner-ACCEPTED at `bf6e9d3112ca63f634243ad3525b759daa42191a`; earlier pending-foundation statements are historical. Phase 2.2.1 received a conditional independent pass. Targeted remediation is implemented and awaits independent re-review and owner acceptance. Phase 2.2.2 and later remain PLANNED. No development authentication migration is applied by this task.

CSRFView is a thin users APIView with a response serializer/OpenAPI annotation, JSON renderer and never_cache dispatch. No service/model is needed. get_token uses request._request; installed Django's response middleware owns Set-Cookie and Vary. DRF's built-in APIView wrapper does not establish anonymous unsafe-request CSRF protection; no new csrf_exempt or global bypass was added. The probe is a plain Django view with native csrf_protect in the E2E-only URLConf. The harness keeps masked tokens only in transient JS memory, displays statuses, and uses real same-origin fetch/cookie transport. No React/dependency/Docker/CI changes. Production/admin deployments require HTTPS with Secure cookies; explicit isolated test settings use HTTP. Actual HTTPS browser proof remains Phase 2.2.8.

CSRFView.handle_exception first delegates to DRF. For MethodNotAllowed and NotAcceptable it adds the native code to that response, retaining its localized detail and headers. This change is local to CSRFView. Only masked response values cross from test-process memory into the page for pairing checks. Raw cookie comparisons stay in Python.
