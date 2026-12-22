# REST API
统一前缀 /api/v1/，JSON，UUID，ISO 8601，金额字符串。列表分页默认20，支持 search、ordering 及业务筛选。错误包含 code、detail、field_errors（可选）；400 参数错误、401 未认证、403 禁止、404 不存在、409 状态/版本/幂等冲突。以下为接口契约草案。

| Method | Path | 功能 |
|---|---|---|
| POST | auth/login/, auth/refresh/, auth/logout/, auth/change-password/ | 认证 |
| GET | auth/me/ | 当前用户 |
| GET/POST | users/ | 用户列表/创建 |
| GET/PATCH | users/{id}/ | 用户详情/编辑 |
| POST | users/{id}/activate/, users/{id}/deactivate/ | 账号状态 |
| GET | delivery-agents/ | 送货人列表 |
| GET/POST | goods/, recipients/ | 列表/创建 |
| GET/PATCH/DELETE | goods/{id}/, recipients/{id}/ | 详情/编辑/删除 |
| POST | goods/{id}/assign/, goods/bulk-assign/ | 分配 |
| POST | goods/{id}/start-delivery/, goods/{id}/cancel/ | 状态操作 |
| GET | goods/{id}/deliveries/, goods/{id}/returns/ | 历史 |
| GET | recipients/{id}/goods/, recipients/{id}/statistics/ | 收货统计 |
| GET/POST | deliveries/, returns/ | 列表/确认 |
| GET | deliveries/{id}/, returns/{id}/ | 详情 |
| GET/POST | accounting/entries/ | 总账/手动账目 |
| GET/PATCH/DELETE | accounting/entries/{id}/ | 详情/修改/删除 |
| GET | accounting/summary/, accounting/agents/, accounting/agents/{id}/ | 汇总 |
| GET/POST | settlements/ | 结算 |
| GET | settlements/{id}/ | 详情 |
| POST | settlements/{id}/cancel/ | 取消结算 |
| GET | settings/ | 配置 |
| PATCH | settings/delivery-fee/ | 修改单价 |
| GET | dashboard/summary/, dashboard/delivery-trends/, dashboard/accounting-trends/ | 统计 |
| GET | audit-logs/, audit-logs/{id}/ | 审计 |
| GET | goods/export/, recipients/export/, accounting/entries/export/ | CSV/XLSX |
| GET | health/, schema/, docs/ | 健康/OpenAPI |

配送 POST 请求：goods_id、quantity、idempotency_key、notes；返回累计有效数量、剩余数量、status、delivery_fee_generated、delivery_fee_amount。退货请求：delivery_id、quantity、reason、idempotency_key。账目请求：delivery_agent_id、reason、amount、direction（送货人视角）、transaction_date。结算请求：delivery_agent_id、amount、direction、payment_method、paid_at、idempotency_key（建议加入数据库唯一字段）。货物 PATCH 携带 version。导出遵循筛选和权限，防止 CSV 公式注入。
