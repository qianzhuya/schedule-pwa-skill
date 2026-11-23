# 拾光日程 · FastAPI 后端

负责账号登录、日程持久化、DeepSeek 自然语言解析，以及百度 OCR 课表图片导入。所有密钥只保存在服务端环境变量中，前端不会接触。

## 目录

```
backend/
├─ app/
│  ├─ main.py              # FastAPI 入口、CORS、建表、健康检查
│  ├─ config.py            # 环境变量配置
│  ├─ database.py          # SQLite 引擎 / Session / 建表
│  ├─ models.py            # User、Event 表
│  ├─ security.py          # PBKDF2 密码哈希、JWT、登录依赖
│  ├─ schemas.py           # 请求 / 响应模型与清洗规则
│  ├─ schedule_utils.py    # AI 结果归一化、汇总文案、落库
│  ├─ prompt.py            # 普通日程 / 课表两套提示词
│  ├─ deepseek_client.py   # DeepSeek 调用 + JSON 容错
│  ├─ ocr_client.py        # 百度 OCR（access_token 缓存）
│  ├─ timeutils.py
│  └─ routers/
│     ├─ auth.py           # /api/auth/*
│     ├─ events.py         # /api/events/*
│     └─ ai.py             # /api/parse-schedule、/api/ocr/import-schedule
├─ data/                   # SQLite 数据库（运行时生成，已 ignore）
├─ requirements.txt
└─ .env.example
```

## 本地启动

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # macOS/Linux 用 cp
# 编辑 .env：DEEPSEEK_API_KEY、JWT_SECRET、BAIDU_OCR_API_KEY / SECRET_KEY
```

启动：

```bash
uvicorn app.main:app --reload --port 8000
```

- 健康检查：<http://127.0.0.1:8000/api/health>
- 交互文档：<http://127.0.0.1:8000/docs>
- 数据库文件：`backend/data/shiguang.db`（自动创建，WAL 模式）

生成随机 JWT 密钥：

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## 鉴权

除注册、登录、健康检查外，所有接口都需要：

```http
Authorization: Bearer <access_token>
```

注册 / 登录返回：

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": { "id": 1, "username": "alice", "created_at": "2026-11-13T20:00:00" }
}
```

- 密码使用 PBKDF2-HMAC-SHA256（26 万次迭代，随机盐）哈希
- JWT 默认 30 天有效，可在 `.env` 用 `JWT_EXPIRE_DAYS` 调整
- 日程查询全部带 `user_id` 过滤，越权访问返回 404

## 接口

### 探活

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 最简健康检查（`{"status":"ok"}`），Railway / 反向代理探活用 |
| GET | `/api/health` | 详细健康检查：模型、DeepSeek / OCR 是否配置、数据库类型 |

### 账号

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/auth/register` | 注册，返回 token |
| POST | `/api/auth/login` | 登录，返回 token |
| GET | `/api/auth/me` | 当前用户 |

### 日程

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/events?from=2026-11-16&to=2026-11-22` | 查询自己的日程；`from` / `to` 可省略或传 ISO 时间 |
| POST | `/api/events` | 新建日程 |
| POST | `/api/events/bulk` | 批量新建（旧数据迁移） |
| PUT | `/api/events/{id}` | 局部更新；只传 `start` 时结束时间自动顺延 1 小时 |
| DELETE | `/api/events/{id}` | 删除 |

新建请求：

```json
{
  "title": "高等数学",
  "start": "2026-11-16T08:00:00",
  "end": "2026-11-16T09:40:00",
  "remark": "地点：A101",
  "priority": "高"
}
```

响应：

```json
{
  "id": 1,
  "title": "高等数学",
  "start": "2026-11-16T08:00:00",
  "end": "2026-11-16T09:40:00",
  "remark": "地点：A101",
  "priority": "高",
  "source": "manual"
}
```

`source` 取值：`manual`（手动）、`ai`（文字解析）、`ocr`（课表导入）、`import`（旧数据迁移）。

### 文字解析

`POST /api/parse-schedule`（需登录）

```json
{ "message": "下周一至周五每天晚上 7 点学习英语", "timezone": "Asia/Shanghai" }
```

解析结果会直接写入当前账号，返回带 `id` 的 `events` 和 `summary`、`count`。

### 课表 OCR 导入

`POST /api/ocr/import-schedule`（需登录，multipart）

```bash
curl -X POST http://127.0.0.1:8000/api/ocr/import-schedule \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@timetable.jpg" \
  -F "timezone=Asia/Shanghai"
```

- 支持 JPG / PNG / WEBP / BMP，默认上限 3MB
- 百度 OCR 识别后，用课表提示词解析，并按「今天起未来 4 周」展开课程
- 返回额外字段：`ocr_text`（原文，最多 4000 字）、`ocr_line_count`（识别行数）
- 百度密钥未配置时返回 503，额度 / QPS 问题会给出对应中文提示

## 环境变量

| 变量 | 说明 | 默认值 |
| --- | --- | --- |
| `DEEPSEEK_API_KEY` | DeepSeek 密钥（必填） | 空 |
| `DEEPSEEK_API_BASE` | API 地址 | `https://api.deepseek.com/v1` |
| `DEEPSEEK_MODEL` | 模型 | `deepseek-chat` |
| `DEEPSEEK_TIMEOUT` | DeepSeek 超时（秒） | `45` |
| `JWT_SECRET` | JWT 签名密钥（生产必改） | 开发默认值 |
| `JWT_EXPIRE_DAYS` | 登录有效期（天） | `30` |
| `BAIDU_OCR_API_KEY` | 百度 OCR API Key | 空 |
| `BAIDU_OCR_SECRET_KEY` | 百度 OCR Secret Key | 空 |
| `BAIDU_OCR_ENDPOINT` | OCR 接口 | `.../accurate_basic` |
| `BAIDU_OCR_TIMEOUT` | OCR 超时（秒） | `30` |
| `MAX_UPLOAD_MB` | 上传图片上限（MB） | `3` |
| `DATABASE_URL` | SQLAlchemy 连接串 | `sqlite:///backend/data/shiguang.db` |
| `ALLOWED_ORIGINS` | 允许跨域的前端地址，逗号分隔 | 本地 5173 |
| `ALLOWED_ORIGIN_REGEX` | 可选，正则匹配额外域名 | 空 |
| `DEFAULT_TIMEZONE` | 兜底时区 | `Asia/Shanghai` |
| `MAX_EVENTS` | 单次最多写入日程数 | `120` |

## 部署提示

> Railway 网页端完整步骤（gravy-truck 项目、PostgreSQL 引用、环境变量、部署后验证、常见报错）见 [docs/railway-deploy.md](../docs/railway-deploy.md)。

后端可以部署到 Render、Railway、Fly.io、VPS 或任意支持 Python 的平台：

- 启动命令：`uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- 必须配置 `DEEPSEEK_API_KEY`、`JWT_SECRET`、`BAIDU_OCR_API_KEY`、`BAIDU_OCR_SECRET_KEY`
- SQLite 需要挂载持久磁盘：

```env
DATABASE_URL=sqlite:////var/data/shiguang.db
```

- 建议单实例运行；多实例请改用 PostgreSQL 等外部数据库
- 把前端域名加入 `ALLOWED_ORIGINS`，例如
  `ALLOWED_ORIGINS=https://schedule.example.pages.dev`
- 预览域名可用正则放行：
  `ALLOWED_ORIGIN_REGEX=https://([a-z0-9-]+\.)*pages\.dev`
- 前端构建时设置 `VITE_API_BASE_URL` 指向该后端地址
