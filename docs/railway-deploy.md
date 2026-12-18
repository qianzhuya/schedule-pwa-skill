# 拾光日程后端 · Railway 部署手册

> 适用范围：`backend/`（FastAPI）+ Railway **gravy-truck** 已有项目。
> 方式：**全部在 Railway 网页端手动配置**，不使用 Railway CLI / MCP。
> 最后核对：2026-12-18（含 Neon pooled connection、`/health` 与 `railway.json`）。

## 0. 前置检查清单

部署前确认以下三件事，缺一项 Railway 构建就会失败或行为不符合预期：

1. **部署所需代码已推送到 GitHub**：至少包含 `backend/app/database.py`（Neon PostgreSQL 驱动）、`backend/requirements.txt`、`backend/app/main.py`、`backend/railway.json` 和 `backend/.python-version`。在 Railway 的 **Source → Branch** 选择包含这些提交的分支。
2. **Root Directory 必须设为 `backend`**。仓库根目录有 `package.json`，不设的话 Nixpacks 会当成 Node 项目构建。
3. **使用 Neon 托管 PostgreSQL**。Railway 只运行 FastAPI；不要把 `DATABASE_URL` 配成 Railway PostgreSQL 的引用。容器文件系统是临时的，不能在 Railway 上依赖 SQLite 持久化数据。

## 1. 健康接口与本地自测

后端提供两个探活接口：

| 接口 | 返回 | 用途 |
| --- | --- | --- |
| `GET /health` | `{"status":"ok"}` | 最轻量探活，不依赖数据库 / 外部服务，Railway 探活首选 |
| `GET /api/health` | `status / model / key_configured / ocr_configured / database` | 部署后人工核对配置 |

`backend/railway.json` 中 `healthcheckPath` 为 `/api/health`，二者都返回 200，任选其一即可。

### 本地自测命令（Git Bash / Windows）

```bash
cd /d/schedule-pwa-skill/backend

# 安装依赖并检查完整性
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pip check

# 启动后端
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

另开终端验证：

```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/api/health

# 注册 → 拿 token → 建日程
curl -s -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"secret123"}'

curl -s http://127.0.0.1:8000/api/auth/me \
  -H "Authorization: Bearer <access_token>"

curl -s -X POST http://127.0.0.1:8000/api/events \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"title":"自测日程","start":"2026-11-15T09:00:00"}'
```

模拟 Railway 的 `$PORT` 启动方式：

```bash
PORT=8000 .venv/Scripts/python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

浏览器打开 <http://127.0.0.1:8000/docs> 可交互式点测。中文在 Windows 控制台显示乱码时执行 `export PYTHONUTF8=1`。

## 2. Railway 网页端完整步骤

### 第 1 步：进入项目

打开 <https://railway.com/dashboard>，进入已有的 **gravy-truck** 项目。

### 第 2 步：在 Neon 创建 PostgreSQL 数据库

1. 在 [Neon 控制台](https://console.neon.tech/) 创建项目和数据库；选择与 Railway 服务相近的区域以减少网络延迟。
2. 打开项目的 **Connect** 面板，选择数据库和角色，启用 pooled connection，然后复制连接串。
3. 确认连接串是 `postgresql://` 格式并保留 `sslmode=require`。连接串含密码，只粘贴到 Railway 服务的密钥变量，不要提交到 Git 或发到聊天中。
4. 如果 Railway 服务已存在 `DATABASE_URL` 的 `${{Postgres.DATABASE_URL}}` 引用，稍后在 Railway Variables 中删除该引用并换成 Neon 连接串；不需要创建 Railway PostgreSQL 插件。

### 第 3 步：创建后端服务

1. **+ New** → **GitHub Repo** → 选择拾光日程仓库 → **Deploy Now**（首次需授权 Railway 访问 GitHub）。
2. 进入新服务 → **Settings**：
   - **Source → Root Directory**：`backend`（**最关键**）
   - **Source → Branch**：要部署的分支（如 `feat/capacitor-app` 或 `main`）

### 第 4 步：构建与启动配置（Settings → Deploy）

| 项目 | 值 |
| --- | --- |
| Builder | Nixpacks |
| Build Command | `pip install --upgrade pip && pip install -r requirements.txt`（或留空让 Nixpacks 自动安装） |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Healthcheck Path | `/api/health`（或 `/health`） |
| Healthcheck Timeout | `120` |
| Restart Policy | On Failure |

`backend/railway.json` 已包含上述配置；若 Railway 未自动读取，就按此表手动填写——**以网页配置为准**。
构建时若 Python 版本识别异常，在 Variables 中加 `NIXPACKS_PYTHON_VERSION=3.12`。

### 第 5 步：环境变量（Variables）

| 变量 | 值 | 必填 |
| --- | --- | --- |
| `DATABASE_URL` | 直接粘贴 Neon 控制台复制的 pooled connection string；保留 `sslmode=require`，**不要选 Add Reference，也不要填 Railway Postgres URL** | ✅ |
| `JWT_SECRET` | 在可信本地环境生成随机值：`python -c "import secrets; print(secrets.token_urlsafe(48))"`；只填入 Railway Variables | ✅ |
| `DEEPSEEK_API_KEY` | `sk-...` | 用 AI 解析则必填 |
| `BAIDU_OCR_API_KEY` | 百度 OCR API Key | 图片导入课表则必填 |
| `BAIDU_OCR_SECRET_KEY` | 百度 OCR Secret Key | 同上 |
| `ALLOWED_ORIGINS` | 见下方说明；仅部署 API 时可暂不设置，前端上线前需填入真实来源 | 初次可选 |
| `DEFAULT_TIMEZONE` | `Asia/Shanghai` | 可选 |
| `MAX_EVENTS` | `120` | 可选 |
| `DEEPSEEK_API_BASE` / `DEEPSEEK_MODEL` / `DEEPSEEK_TIMEOUT` | 默认 `https://api.deepseek.com/v1` / `deepseek-chat` / `45` | 可选 |
| `BAIDU_OCR_ENDPOINT` / `BAIDU_OCR_TIMEOUT` / `MAX_UPLOAD_MB` | 后端默认值即可 | 可选 |

前端目前尚未部署，因此**不要把示例域名占位符原样填入 Railway**。仅从本地 Vite 或 Capacitor 客户端测试时，可使用以下来源（也可暂不设置，代码默认值已包含这些本地来源）：

```env
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,https://localhost,capacitor://localhost
```

- `https://localhost`、`capacitor://localhost`：Android APK（Capacitor WebView）的源，**漏写会导致 APK 内所有接口 CORS 失败**
- 前端部署后，将它的**真实 HTTPS 域名**追加到 `ALLOWED_ORIGINS`，多个来源用逗号分隔，不带结尾 `/`；不要使用 `https://你的前端域名` 之类占位符作为实际值。
- 预览域名可另加 `ALLOWED_ORIGIN_REGEX`，例如 `https://([a-z0-9-]+\.)*pages\.dev`

保存后 Railway 会自动触发一次 Redeploy。

> Railway 会自动提供 `$PORT`，不需要手动设置。Neon 连接串保存在 Railway 后端服务的 Variables 中，不要加到前端 `.env` 或 `VITE_*` 变量。

### 数据库初始化与已有数据迁移

本次部署已确认没有需要保留的旧 SQLite 数据，因此 Neon 空库可以直接使用，无需导入或迁移命令。应用启动时调用 `Base.metadata.create_all()` 自动创建缺少的表。此项目目前没有 Alembic 迁移脚本；今后若需要保留其他数据库中的数据，必须先备份、导入并校验，不能只更改 `DATABASE_URL`。

### 第 6 步：生成公网域名

**Settings → Networking → Public Networking → Generate Domain**，得到形如
`https://shiguang-api-production-xxxx.up.railway.app` 的地址（HTTPS 自动配置）。

### 第 7 步：部署并观察日志

1. 点 **Deploy** / **Redeploy**。
2. **Build Logs**：应看到 `pip install -r requirements.txt` 成功。
3. **Deploy Logs** 应包含：
   ```
   Database ready (postgresql)
   Application startup complete.
   Uvicorn running on http://0.0.0.0:XXXX
   ```
   日志只显示数据库类型，不会显示含密码的连接串。若出现 `JWT_SECRET 正在使用默认值...` 警告，说明 Railway 后端服务没有配置 `JWT_SECRET`。

### 第 8 步：部署后验证

```bash
curl -s https://你的域名.up.railway.app/health
# 期望 {"status":"ok"}

curl -s https://你的域名.up.railway.app/api/health
# 期望 database 为 "postgresql"，key_configured 为 true

# 注册一个临时测试账号，并继续在 /docs 测试登录、日程写入和读取
curl -s -X POST https://你的域名.up.railway.app/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"railwaytest","password":"secret123"}'
```

也可打开 `https://你的域名.up.railway.app/docs` 逐项点测。
确认 `/api/health` 的 `database` 为 `postgresql`，并实际验证注册、登录和日程读写。该健康接口只报告数据库类型；应用启动成功并完成功能读写，才可确认连接可用。若仍显示 `sqlite`，检查 Railway 服务 Variables 中的 `DATABASE_URL` 是否已换成 Neon pooled connection string。

### 第 9 步：前端对接

1. 根目录 `.env`（或 Pages / Vercel 环境变量）：
   ```env
   VITE_API_BASE_URL=https://你的域名.up.railway.app
   ```
   只填域名，**不要带 `/api`**（`src/api/client.js` 会自动拼接）。
2. 重新构建并部署前端：`npm run build`。
3. APK：更新 `.env.app` 中的 `VITE_API_BASE_URL` 为同一地址 → `npm run build:app` → `npx cap sync android` → 重新打包安装。
4. 手机打开 App 登录成功，即说明 CORS 与域名配置正确。

## 3. 常见报错速查

| 现象 | 原因 / 处理 |
| --- | --- |
| Build 日志出现 npm/node 命令 | Root Directory 未设为 `backend` |
| Healthcheck failed | Start Command 端口未写 `$PORT`，或健康路径错误；先确认本地 `/api/health` 可访问 |
| Deploy 日志 `JWT_SECRET 正在使用默认值` | Railway 后端服务未配置 `JWT_SECRET` |
| `/api/health` 显示 `database: sqlite` | Railway 后端服务没有生效的 Neon `DATABASE_URL` |
| 启动时报数据库 DNS、认证或 SSL 错误 | 检查 Neon pooled connection string 的数据库、角色和密码是否正确，保留 `sslmode=require`，并确认没有误填 Railway Postgres 内部 URL |
| 网页正常、APK 报 CORS/网络错误 | `ALLOWED_ORIGINS` 漏写 `https://localhost,capacitor://localhost` |
| 上传课表 415/422 | 检查 `BAIDU_OCR_*`；`/api/health` 的 `ocr_configured` 应为 `true` |
| 本地 Windows 控制台中文乱码 | 终端编码问题，`export PYTHONUTF8=1` |

## 4. 相关文件

- `backend/railway.json`：Nixpacks 构建、启动命令、健康检查配置
- `backend/.python-version`：Railway 使用的 Python 版本（3.12.7）
- `backend/app/main.py`：`/health` 与 `/api/health` 接口定义
- `backend/.env.example`：本地环境变量模板
