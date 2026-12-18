# OfferFlow

OfferFlow 是一个面向求职投递的多岗位跟踪、简历证据匹配和技能进阶 Agent。

它把分散在招聘平台收藏、Excel、备忘录和聊天记录中的求职信息集中起来，帮助用户：

- 跟踪岗位、状态、截止时间和准备任务
- 保存简历与项目证据
- 判断岗位要求是满足、部分满足还是缺少证据
- 排除性格、态度和工作条件等不适合基于简历判断的主观要求
- 为真实技能缺口搜索公开学习资料
- 基于抓取的网页正文生成带来源的学习计划
- 在用户明确确认后保存计划

SourceLens 是独立项目，与本仓库、数据库、Redis 和 `.env` 完全分离。

## 当前状态

当前 OfferFlow 主干已经在本地形成完整闭环：

- FastAPI 网页和 API
- PostgreSQL 持久化
- Redis 缓存与学习计划草稿
- Function Calling Agent
- 上下文预算与历史摘要
- 投递跟踪页面
- 简历证据匹配
- DeepSeek 模型辅助分类和匹配
- Tavily 搜索
- 受限网页抓取和安全校验
- 学习计划降级
- 来源快照和引用校验
- Basic Auth

主要限制：

- 外部用户试用尚未完成
- 当前仍是单用户数据模型，没有账号级数据隔离
- 公网正式开放前必须配置 HTTPS
- 外部网页和模型结果仍需在实际使用中持续验证

## 核心流程

### 1. 投递跟踪

```text
粘贴完整岗位 JD
→ 解析岗位要求
→ 创建投递记录
→ 跟踪投递状态
→ 记录状态历史
→ 添加和完成准备任务
```

### 2. 简历证据匹配

```text
保存简历或项目证据
→ 切成 EvidenceChunk
→ 对岗位要求分类
→ 检查 matched / partial / missing
→ 校验模型使用的 evidence_id
→ 返回匹配理由和证据
```

### 3. 联网学习计划

```text
读取模型匹配结果
→ 过滤不可学习要求
→ 有 Playbook 时使用人工模板
→ 无 Playbook 时使用通用骨架
→ 生成动态 search_topics
→ Tavily 搜索
→ 安全抓取正文
→ DeepSeek 生成学习建议
→ 服务端附加 evidence_quote
→ Redis 暂存草稿
→ 用户确认后保存 PostgreSQL
```

## 整体架构

```text
浏览器
├─ /static/applications.html
└─ /static/chat.html
        │ HTTP
        ▼
FastAPI + Basic Auth
├─ 投递和任务 REST API
├─ Agent / SSE
├─ 简历证据服务
├─ DeepSeek 匹配与计划服务
├─ Tavily 搜索服务
├─ 受限网页抓取
├─ PostgreSQL
└─ Redis
```

## 技术栈

- Python 3.13
- FastAPI、Pydantic
- SQLAlchemy 2.x、PostgreSQL 16、Psycopg 3
- Redis 7
- OpenAI Python SDK，调用兼容 OpenAI 接口的 DeepSeek
- Tavily Search API
- httpx、BeautifulSoup
- 原生 HTML、CSS、JavaScript
- Docker、Docker Compose
- Nginx

## 项目目录

```text
main.py                     FastAPI、认证、页面 API、基础 Todo CRUD
agent.py                    Function Calling ReAct 循环
tools.py                    Agent 工具声明和函数注册
context.py                  上下文预算、历史裁剪和摘要
schemas.py                  HTTP 请求、响应模型
models.py                   SQLAlchemy 数据表
database.py                 Engine、Base、Session
cache.py                    Redis 异步/同步客户端

application_service.py      投递创建、查询、删除
job_parser.py               JD 结构化解析
status_service.py           投递状态机和状态历史
task_service.py             准备任务
evidence_service.py         证据切片、本地匹配和模型匹配入口
llm_evidence_match.py       DeepSeek 分类、匹配和结果校验
requirement_policy.py       要求分类处理策略
learning_resource_service.py 搜索、抓取和片段收集
search_client.py            Tavily 客户端
resource_guard.py           URL 和 DNS 安全校验
resource_fetcher.py         并发网页抓取
learning_plan_service.py    计划验证和持久化
skill_catalog.py            可选 Playbook
plan_service.py             准备任务草稿
reflection_service.py       匹配结果一致性检查
grounded_plan_service.py    最终联网计划编排

static/applications.html    投递页面结构
static/applications.css     投递页面样式
static/applications.js      投递页面交互
static/chat.html            Agent 聊天页面
```

## 要求分类与匹配状态

岗位要求会分为：

```text
technical_skill
tool_skill
domain_knowledge
experience
education
certificate
soft_skill
motivation_attitude
work_condition
non_learning_constraint
unknown
```

匹配状态：

```text
matched
partial
missing
not_applicable
```

只有技术技能、工具技能、行业知识和实践经历允许进行证据匹配并进入学习计划。

软技能、性格态度、加班调休等工作条件不会被解释为能力缺失，也不会生成技能课程。

## 学习计划状态

```text
curated_grounded
= Playbook + 真实网页来源

generated_grounded
= 无 Playbook + 真实网页来源

curated_template
= 有 Playbook，但外部资料不可用

model_only
= 无 Playbook、无外部资料，由模型生成基础建议

basic_fallback
= 外部资料和模型均失败，返回通用骨架
```

未生成计划的非学习要求写入：

```text
planning_exclusions
```

## 来源快照

每个成功来源保存：

```json
{
  "source_id": "RESOURCE_1",
  "title": "网页标题",
  "url": "https://example.com/source",
  "final_url": "https://example.com/source",
  "fetched_at": "2026-11-19T10:00:00+00:00",
  "excerpt": "实际抓取正文中的连续片段",
  "search_score": 0.83,
  "evidence_quote": "由服务端填入的连续原文"
}
```

模型不能生成 URL 或原文。模型只选择 `source_id`，服务端据此映射真实来源。

## 安全边界

### 网页抓取

- 只允许 HTTP/HTTPS
- 禁止 URL 账号密码
- 只允许 80/443 端口
- 禁止内网、回环、链路本地和非公网地址
- 校验 DNS 的所有解析结果
- 关闭自动重定向
- 每次重定向重新校验
- 最多 3 次重定向
- 单页超时 10 秒、连接超时 3 秒
- 最多同时抓取 2 个网页
- 最多重试 2 次
- 响应正文最大 2 MB
- 只接受 HTML 和纯文本

已知限制：DNS 校验与实际连接之间仍存在 DNS 重绑定竞态，当前版本没有固定连接 IP。

### 认证与密钥

- `.env` 不进入 Git 和 Docker 镜像
- 除 `/health` 外的页面与 API 都要求 Basic Auth
- 缺少认证配置时默认 fail closed
- 日志与文档不能保存完整 API Key
- 公网正式开放前必须使用 HTTPS；HTTP 上的 Basic Auth 不是安全传输方案

### 提示注入与引用

- 网页正文被标记为不可信数据，不是系统指令
- 模型不能改变工具权限或绕过用户确认
- 引用必须使用服务端分配的 `source_id`
- `evidence_quote` 由服务端从抓取片段中填入
- 搜索摘要不能代替实际网页正文

## Agent 工具

当前注册 14 个工具：

```text
create_application
delete_application
update_application_status
list_due_applications
add_evidence_document
match_resume_evidence
parse_job_json
build_preparation_plan
create_application_task
list_application_tasks
complete_application_task
reflect_match_result
build_learning_plan
save_learning_plan
```

Agent 支持：

- 最大 5 轮模型调用
- 单工具超时
- 异步模型、搜索和抓取
- 同步数据库工具放入线程池
- 工具参数 JSON 错误降级
- 工具异常作为观察结果返回模型

## 主要 API

除 `/health` 外，API 均受 Basic Auth 保护。

### 投递

```text
POST   /api/jobs/parse
POST   /api/applications
GET    /api/applications
GET    /api/applications/{id}
PATCH  /api/applications/{id}/status
```

### 任务

```text
POST   /api/applications/{id}/tasks
PATCH  /api/applications/{id}/tasks/{task_id}
```

### 学习计划

```text
POST /api/applications/{id}/learning-plan/draft
POST /api/applications/{id}/learning-plan/grounded-draft
GET  /api/applications/{id}/learning-plan/grounded-draft
POST /api/applications/{id}/learning-plan
GET  /api/applications/{id}/learning-plan
```

页面保存计划时只提交：

```json
{
  "available_hours_per_week": 10,
  "confirmed": true
}
```

后端从 Redis 读取同一份已经展示的草稿，避免保存任意伪造 items。

### 搜索与聊天

```text
GET  /api/search/preview
POST /ask/stream
```

### 工程底座

项目仍保留 User/Todo CRUD，用于展示 FastAPI、SQLAlchemy 和 Redis 基础能力：

```text
/users
/todos
```

它们不是 OfferFlow 的主业务入口。

## 本地运行

### 1. 配置环境变量

只有 `.env` 不存在时才复制模板：

```powershell
Copy-Item .env.example .env
```

必须配置：

```env
DEEPSEEK_API_KEY=...
SEARCH_API_KEY=...
APP_AUTH_ENABLED=true
APP_USERNAME=offerflow
APP_PASSWORD=使用强密码
```

可选变量：

```env
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
SEARCH_PROVIDER=tavily
SEARCH_BASE_URL=https://api.tavily.com
APP_PORT=8002
CONTEXT_TOKEN_BUDGET=6000
SUMMARY_TOKEN_BUDGET=800
RECENT_MESSAGE_LIMIT=20
REDIS_URL=
REDIS_HOST=localhost
REDIS_PORT=6379
```

### 2. 启动容器

```powershell
cd D:\code\api
docker compose up -d --build
docker compose ps
```

健康接口：

```powershell
Invoke-RestMethod http://127.0.0.1:8002/health
```

### 3. 打开页面

投递跟踪：

```text
http://127.0.0.1:8002/static/applications.html
```

Agent 聊天：

```text
http://127.0.0.1:8002/static/chat.html
```

API 文档：

```text
http://127.0.0.1:8002/docs
```

浏览器登录一次后会继续携带 Basic Auth 凭据。

## 投递页面操作

### 新建投递

```text
填写公司、岗位、地点、截止时间
→ 粘贴完整 JD
→ 解析 requirements
→ 解析失败或 requirements 为空时取消创建
→ 创建成功后自动打开详情
```

### 状态和任务

```text
修改状态并填写备注
→ 写入状态历史

添加任务
→ pending

点击完成任务
→ done
```

### 联网计划

```text
输入每周学习时间
→ 生成草稿
→ 查看分类、降级状态和来源
→ 打开来源核对
→ 确认保存
```

未保存草稿在 Redis 中保留 15 分钟。刷新页面或重新选择岗位会自动恢复草稿；保存成功后草稿缓存会被清除。

## 测试

### 单元和离线测试

```powershell
cd D:\code\api
$tests = Get-ChildItem . -Filter 'test_*.py' |
    Where-Object { $_.Name -ne 'test_offerflow_tools.py' } |
    ForEach-Object { $_.FullName }

.\.venv\Scripts\python.exe -m pytest -q @tests
```

当前结果：

```text
51 passed
```

外部 DeepSeek、Tavily、Redis、网页和数据库在多数测试中使用 mock 或临时 SQLite 隔离。

### 综合工具演练

```powershell
.\.venv\Scripts\python.exe test_offerflow_tools.py
```

### 固定本地匹配评测

```powershell
.\.venv\Scripts\python.exe evaluate_matching.py
```

当前为 4/4、accuracy 1.0。该结果只代表四条固定样例，不代表真实岗位准确率。

### 上下文压测

```powershell
.\.venv\Scripts\python.exe context_demo.py
```

验证 100 轮历史在 6000 token 预算内完成摘要和最近消息保留。

## 数据库迁移

SQLAlchemy `create_all()` 只创建缺失表，不修改已有列。

删除废弃的 `event_date`：

```powershell
docker compose exec -T db psql `
  -U postgres `
  -d agentdb `
  -c "ALTER TABLE IF EXISTS application_status_events DROP COLUMN IF EXISTS event_date;"
```

## 已知限制

- 单用户 MVP，投递和证据没有按用户隔离
- 多个人共用数据库时证据会互相混用
- 指纹只使用公司和岗位名，同名岗位可能误判为重复
- Playbook 只包含 Python、LLM API、RAG、Redis
- 页面保存与 Agent 保存已经统一到 Redis 草稿，但草稿内存态只保留 15 分钟
- 模型选择正确 `source_id` 不保证该来源一定最适合
- 学习建议是辅助内容，不代表录用概率或专业认证
- 尚无真实外部用户反馈
- 还没有真实浏览器 E2E 自动化测试
- 公网正式试用前仍需 HTTPS
- 当前为单实例部署，没有多副本和高可用
