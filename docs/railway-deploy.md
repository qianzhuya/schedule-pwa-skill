# 拾光日程后端 · Railway 部署手册

> 适用范围：`backend/`（FastAPI）+ Railway **gravy-truck** 已有项目。
> 方式：**全部在 Railway 网页端手动配置**，不使用 Railway CLI / MCP。
> 最后核对：2026-11-14（含 `/health` 健康接口与 `railway.json`）。

## 0. 前置检查清单

部署前确认以下三件事，缺一项 Railway 构建就会失败或行为不符合预期：

1. **文件已推送到 GitHub**：`backend/app/main.py`（含 `/health`）、`backend/railway.json`、`backend/.python-version`。
   ```bash
   cd /d/schedule-pwa-skill
   git add backend/app/main.py backend/railway.json backend/.python-version \
           docs/railway-deploy.md README.md backend/README.md
   git commit -m "chore(backend): add /health endpoint and Railway deploy guide"
   git push
   ```
2. **Root Directory 必须设为 `backend`**。仓库根目录有 `package.json`，不设的话 Nixpacks 会当成 Node 项目构建。
3. **使用 Railway PostgreSQL 插件，不要用 SQLite**。容器文件系统是临时的，每次重新部署 SQLite 数据都会丢失。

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
PORT=8000 .venv/Scripts/python.exe -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

浏览器打开 <http://127.0.0.1:8000/docs> 可交互式点测。中文在 Windows 控制台显示乱码时执行 `export PYTHONUTF8=1`。

## 2. Railway 网页端完整步骤

### 第 1 步：进入项目

打开 <https://railway.com/dashboard>，进入已有的 **gravy-truck** 项目。

### 第 2 步：添加 PostgreSQL（项目里没有时）

1. 右上角 **+ New** → **Database** → **Add PostgreSQL**。
2. 等初始化完成，服务名记为 `Postgres`。
3. 已有可用 Postgres 则跳过本步。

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
| `DATABASE_URL` | **Add Reference** → 选 Postgres 的 `DATABASE_URL`（显示为 `${{Postgres.DATABASE_URL}}`） | ✅ |
| `JWT_SECRET` | 随机长串：`python -c "import secrets; print(secrets.token_urlsafe(48))"` | ✅ |
| `DEEPSEEK_API_KEY` | `sk-...` | 用 AI 解析则必填 |
| `BAIDU_OCR_API_KEY` | 百度 OCR API Key | 图片导入课表则必填 |
| `BAIDU_OCR_SECRET_KEY` | 百度 OCR Secret Key | 同上 |
| `ALLOWED_ORIGINS` | 见下方说明 | ✅ |
| `DEFAULT_TIMEZONE` | `Asia/Shanghai` | 可选 |
| `MAX_EVENTS` | `120` | 可选 |

`ALLOWED_ORIGINS` 会**完全覆盖**代码默认值，必须列全用到的来源（逗号分隔、不带结尾 `/`）：

```env
https://你的前端域名,https://localhost,capacitor://localhost
```

- `https://你的前端域名`：Cloudflare Pages / Vercel 正式域名
- `https://localhost`、`capacitor://localhost`：Android APK（Capacitor WebView）的源，**漏写会导致 APK 内所有接口 CORS 失败**
- 预览域名可另加 `ALLOWED_ORIGIN_REGEX`，例如 `https://([a-z0-9-]+\.)*pages\.dev`

保存后 Railway 会自动触发一次 Redeploy。

### 第 6 步：生成公网域名

**Settings → Networking → Public Networking → Generate Domain**，得到形如
`https://shiguang-api-production-xxxx.up.railway.app` 的地址（HTTPS 自动配置）。

### 第 7 步：部署并观察日志

1. 点 **Deploy** / **Redeploy**。
2. **Build Logs**：应看到 `pip install -r requirements.txt` 成功。
3. **Deploy Logs** 应包含：
   ```
   Database ready: postgresql://...
   Application startup complete.
   Uvicorn running on http://0.0.0.0:XXXX
   ```
   若出现 `JWT_SECRET 正在使用默认值...` 警告，说明 `JWT_SECRET` 没加到后端服务（而不是 Postgres 服务）上。

### 第 8 步：部署后验证

```bash
curl -s https://你的域名.up.railway.app/health
# 期望 {"status":"ok"}

curl -s https://你的域名.up.railway.app/api/health
# 期望 database 为 "postgresql"，key_configured 为 true

curl -s -X POST https://你的域名.up.railway.app/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"railwaytest","password":"secret123"}'
```

也可打开 `https://你的域名.up.railway.app/docs` 逐项点测。
若 `/api/health` 的 `database` 仍为 `sqlite`，说明 `DATABASE_URL` 引用未生效，数据会在下次部署时丢失。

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
| Deploy 日志 `JWT_SECRET 正在使用默认值` | `JWT_SECRET` 未配置，或加在了 Postgres 服务上 |
| `/api/health` 显示 `database: sqlite` | `DATABASE_URL` 未用 Reference 指向 Postgres |
| 登录 401/500，日志 `could not translate host name` | 引用了公共代理地址；改用 `${{Postgres.DATABASE_URL}}` 内部地址 |
| 网页正常、APK 报 CORS/网络错误 | `ALLOWED_ORIGINS` 漏写 `https://localhost,capacitor://localhost` |
| 上传课表 415/422 | 检查 `BAIDU_OCR_*`；`/api/health` 的 `ocr_configured` 应为 `true` |
| 本地 Windows 控制台中文乱码 | 终端编码问题，`export PYTHONUTF8=1` |

## 4. 相关文件

- `backend/railway.json`：Nixpacks 构建、启动命令、健康检查配置
- `backend/.python-version`：Railway 使用的 Python 版本（3.12.7）
- `backend/app/main.py`：`/health` 与 `/api/health` 接口定义
- `backend/.env.example`：本地环境变量模板
