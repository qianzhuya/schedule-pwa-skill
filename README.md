# 拾光日程 · AI Schedule PWA

一个「说一句话、拍一张课表就能排好日程」的个人日历 PWA。左侧与 AI 对话，右侧 FullCalendar 实时渲染；后端用 FastAPI + DeepSeek 解析，数据保存在账号下的 SQLite 数据库中，并附送手机桌面小组件页面。

## 功能

- **账号体系**：注册 / 登录，JWT 身份校验，日程按账号隔离，换设备登录也能同步
- **数据持久化**：SQLite（SQLAlchemy）保存用户与日程，后端重启不丢数据
- **AI 文字排日程**：自然语言交给 DeepSeek，自动展开重复安排、补齐结束时间并写入账号
- **课表照片导入**：上传课表图片 → 百度 OCR 识别文字 → 复用 DeepSeek 解析课表 → 自动展开未来 4 周课程
- **日历**：月 / 周 / 日视图、回到今天、今日高亮、拖拽调整、点击编辑、按优先级着色
- **PWA 桌面小组件**：独立的今日 / 本周速览页，每分钟自动刷新，点击卡片回到完整日历
- **PWA 完整能力**：manifest、192/512/maskable 图标、Service Worker 离线缓存、iOS 添加到主屏幕、App 角标
- **响应式**：桌面左右分栏，移动端 AI 面板变为抽屉 + 悬浮按钮
- **旧数据迁移**：登录后自动把旧版 localStorage 日程导入当前账号（仅当账号下还没有日程）

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | Vue 3 + Vite + TailwindCSS 4 + FullCalendar 6 + dayjs |
| PWA | vite-plugin-pwa（Workbox）+ manifest shortcuts |
| 后端 | FastAPI + SQLAlchemy + SQLite + PyJWT + httpx |
| AI | DeepSeek Chat Completions（JSON Output） |
| OCR | 百度智能云文字识别（accurate_basic，REST 直连） |

## 目录结构

```
.
├─ src/
│  ├─ App.vue                        # 登录态切换与日程状态编排
│  ├─ components/
│  │  ├─ AuthPage.vue                # 登录 / 注册
│  │  ├─ ChatPanel.vue               # AI 对话、课表上传、账号菜单
│  │  ├─ ScheduleCalendar.vue        # FullCalendar 封装与工具栏
│  │  └─ EventEditDialog.vue         # 新建 / 编辑 / 删除弹窗
│  ├─ composables/
│  │  ├─ useAuth.js                  # 登录状态（单例）+ token 失效处理
│  │  └─ useScheduleEvents.js        # 后端日程读写、旧数据迁移
│  ├─ api/
│  │  ├─ client.js                   # fetch 封装、JWT、401 广播
│  │  ├─ auth.js
│  │  └─ schedule.js                 # 解析、OCR、日程 CRUD
│  ├─ widget/WidgetApp.vue           # 手机桌面小组件页
│  ├─ utils/image.js                 # 上传前压缩课表照片
│  └─ style.css
├─ widget.html                       # 小组件入口（独立 manifest）
├─ public/
│  ├─ widget-manifest.webmanifest    # 小组件专用 manifest（iOS 添加到主屏幕）
│  └─ icon-*.png                     # PWA 图标
├─ backend/
│  ├─ app/
│  │  ├─ main.py                     # FastAPI、CORS、建表、健康检查
│  │  ├─ config.py                   # 环境变量
│  │  ├─ database.py                 # SQLite / SQLAlchemy
│  │  ├─ models.py                   # User / Event 表
│  │  ├─ security.py                 # PBKDF2 密码、JWT
│  │  ├─ schemas.py                  # 请求 / 响应模型
│  │  ├─ schedule_utils.py           # AI 结果清洗与落库
│  │  ├─ prompt.py                   # 普通日程 / 课表两套提示词
│  │  ├─ deepseek_client.py          # DeepSeek 调用与 JSON 容错
│  │  ├─ ocr_client.py               # 百度 OCR（access_token 缓存）
│  │  └─ routers/
│  │     ├─ auth.py                  # 注册 / 登录 / 当前用户
│  │     ├─ events.py                # 日程 CRUD（按用户隔离）
│  │     └─ ai.py                    # 文字解析 / 课表图片导入
│  ├─ requirements.txt
│  └─ .env.example
├─ vite.config.js
└─ index.html
```

## 本地开发

### 1. 启动后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp
```

编辑 `backend/.env`：

```env
# DeepSeek
DEEPSEEK_API_KEY=sk-xxxxxxxx

# 登录令牌密钥（生产环境务必换成随机值）
JWT_SECRET=请换成随机字符串
# 生成方式：python -c "import secrets; print(secrets.token_urlsafe(48))"

# 百度 OCR（课表图片导入必需）
BAIDU_OCR_API_KEY=你的_API_Key
BAIDU_OCR_SECRET_KEY=你的_Secret_Key
```

百度 OCR 密钥获取：

1. 登录 [百度智能云控制台](https://console.bce.baidu.com/ai/)
2. 进入「文字识别 OCR」→ 创建应用
3. 在应用列表中复制 `API Key` 和 `Secret Key`
4. 免费额度足够个人使用；额度用完时会收到明确提示

启动：

```bash
uvicorn app.main:app --reload --port 8000
```

- 健康检查：<http://127.0.0.1:8000/api/health>（`ocr_configured` 应为 `true`）
- 交互文档：<http://127.0.0.1:8000/docs>

### 2. 启动前端

```bash
npm install
npm run dev
```

打开 <http://localhost:5173>，先注册一个账号。开发环境 Vite 已将 `/api` 代理到 `http://127.0.0.1:8000`，所以根目录 `.env` 的 `VITE_API_BASE_URL` 可以留空。

> 如果后端换了端口，可用 `VITE_API_TARGET=http://127.0.0.1:8010 npm run dev` 指定代理地址。

### 3. 构建 / 本地验证 PWA

```bash
npm run build
npm run preview
```

> Service Worker 只在构建产物中生效；开发模式默认不注册。
> 手机访问局域网地址时，摄像头 / 文件上传与 PWA 安装需要 HTTPS（localhost 除外）。

## 账号与数据

- 密码使用 PBKDF2-HMAC-SHA256 + 随机盐哈希，仅在数据库保存哈希
- 登录令牌为 JWT（默认 30 天有效），前端保存在 `localStorage`
- 所有日程接口都要求 `Authorization: Bearer <token>`，且只能访问自己的数据
- 数据库文件：`backend/data/shiguang.db`（WAL 模式），已在 `.gitignore` 中排除
- 想清空全部账号与日程：停止后端后删除 `backend/data/` 目录即可
- 旧版浏览器数据迁移：账号下还没有日程时，登录后会自动导入旧 localStorage 日程并删除旧键

## AI 文字解析流程

1. 前端把用户输入和浏览器时区发给 `POST /api/parse-schedule`
2. FastAPI 组装提示词，调用 DeepSeek（JSON 输出模式）
3. 后端校验 / 清洗 JSON，展开重复日程、补齐结束时间、统一成本地时间
4. 解析结果直接写入当前用户的日程表，返回带 `id`、`source: "ai"` 的事件
5. 前端合并进 FullCalendar，并自动跳转到对应日期

## 课表照片导入流程

1. 前端压缩图片（最长边 2000px、JPEG 重编码，控制在约 2.6MB）
2. `POST /api/ocr/import-schedule`（multipart：`file` + `timezone`）
3. 后端调用百度 OCR `accurate_basic`，把识别结果按行拼接
4. 使用课表专用提示词交给 DeepSeek：识别星期、节次、课程名、教室、教师
5. 按「今天起未来 4 周」展开成具体日期的事件，写入当前账号（`source: "ocr"`）
6. 前端展示导入摘要、日程卡片，并可展开查看 OCR 原文核对

说明：

- 如果图片不是课表而是普通日程文字，提示词会退回普通解析规则
- 课表时间优先使用图片中写明的节次时间；没有时按常见作息推断（1-2 节 08:00–09:40 等）
- 单次最多写入 `MAX_EVENTS`（默认 120）条，可在 `.env` 调整

## PWA 手机桌面小组件

小组件页：`/widget.html`（也支持 `?tab=week` 直接打开本周视图）。登录后点击左上角账号头像 → 「打开桌面小组件」即可进入。

- 展示**今天**或**本周**日程，按天分组，点击任意日程回到完整日历对应日期
- 每 60 秒自动刷新，页面重新可见 / 获得焦点时也会刷新
- 支持 App Badge：今天有日程时在桌面图标上显示数量（支持的浏览器）
- 与完整日历共享同一登录状态（同一域名下的 localStorage）

### 安卓

1. Chrome 打开主应用 → 菜单 →「安装应用 / 添加到主屏幕」
2. 长按桌面上的拾光日程图标 → 选择「今日小组件 / 本周小组件」快捷方式
3. 也可以直接打开 `/widget.html` 后添加到主屏幕

> Web PWA 无法像原生 App 那样把小组件嵌入安卓桌面网格。这里的实现是「轻量独立小组件页 + 桌面快捷方式 + 角标」，打开后即为全屏日程速览，并自动刷新。

### iOS

1. Safari 打开 `/widget.html`
2. 分享按钮 →「添加到主屏幕」
3. 小组件页使用独立的 `widget-manifest.webmanifest`，从主屏幕启动会直接进入今日速览

> iOS 的系统级主屏小组件只对原生 App 开放；PWA 侧提供独立小页面 + 主屏幕图标，作为等效方案。

## Android 原生 App（Capacitor）

项目已接入 Capacitor 8 与 LocalNotifications，可打包成可侧载的 Android APK。完整流程见 [`docs/android-packaging.md`](docs/android-packaging.md)。

```bash
npm run build:app          # App 模式构建（禁用 Service Worker）
npx cap sync android
npx cap open android       # 在 Android Studio 里签名打包
```

- App 内后端地址来自 `.env.app`，必须是手机可访问的 HTTPS 地址，不能写 `localhost`。
- 后端 `ALLOWED_ORIGINS` 需要包含 `https://localhost`。
- **PWA 与 App 的 WebView 存储互相隔离**：账号日程由后端同步，登录同一账号即可；本地令牌和旧版日程通过「头像菜单 → 导出/导入数据备份」迁移。
- App 会在日程开始前 10 分钟发送本地通知；退出登录自动清空提醒。
- keystore 放在项目外，仓库已忽略 `*.jks` / `*.keystore`。

## API 一览

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | 否 | 注册并返回 JWT |
| POST | `/api/auth/login` | 否 | 登录并返回 JWT |
| GET | `/api/auth/me` | 是 | 当前用户信息 |
| GET | `/api/events?from=&to=` | 是 | 查询自己的日程，可按日期 / 时间范围过滤 |
| POST | `/api/events` | 是 | 新建日程 |
| POST | `/api/events/bulk` | 是 | 批量导入（旧数据迁移） |
| PUT | `/api/events/{id}` | 是 | 更新日程（支持只传开始 / 结束时间） |
| DELETE | `/api/events/{id}` | 是 | 删除日程 |
| POST | `/api/parse-schedule` | 是 | 文字解析并写入账号 |
| POST | `/api/ocr/import-schedule` | 是 | 课表图片 OCR 解析并写入账号 |
| GET | `/health` | 否 | 最简健康检查，供 Railway / 反向代理探活 |
| GET | `/api/health` | 否 | 详细健康检查（DeepSeek / OCR 配置状态、数据库类型） |

接口返回示例：

```json
{
  "events": [
    {
      "id": 12,
      "title": "学习英语",
      "start": "2026-11-16T19:00:00",
      "end": "2026-11-16T20:00:00",
      "remark": "",
      "priority": "中",
      "source": "ai"
    }
  ],
  "summary": "已识别 5 个日程（11月16日 – 11月20日），已同步到日历。",
  "count": 5
}
```

## 部署

### 前端（Cloudflare Pages）

1. 构建命令：`npm run build`
2. 输出目录：`dist`
3. 环境变量：`VITE_API_BASE_URL=https://your-api.example.com`
4. 建议 `NODE_VERSION=22`
5. 部署后把 Pages 域名加入 `backend/.env` 的 `ALLOWED_ORIGINS`

### 后端（Render / Railway / Fly.io / VPS）

> Railway 网页端完整部署步骤（gravy-truck 项目、PostgreSQL、环境变量、验证与排错）见 [docs/railway-deploy.md](docs/railway-deploy.md)。

- 启动命令：`uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- 必填环境变量：`DEEPSEEK_API_KEY`、`JWT_SECRET`、`BAIDU_OCR_API_KEY`、`BAIDU_OCR_SECRET_KEY`
- SQLite 需要**持久磁盘**：把 `DATABASE_URL` 指向挂载目录，例如
  `DATABASE_URL=sqlite:////var/data/shiguang.db`
- 建议单实例运行；多实例 / 高并发时改用 PostgreSQL（SQLAlchemy 模型可直接迁移）
- CORS：

```env
ALLOWED_ORIGINS=https://schedule.example.pages.dev
# 预览域名可用正则放行
ALLOWED_ORIGIN_REGEX=https://([a-z0-9-]+\.)*pages\.dev
```

- PWA 安装、相机、小组件快捷方式均要求 HTTPS

## 安全说明

- DeepSeek、百度 OCR、JWT 密钥只存在于后端环境变量，前端不接触任何密钥
- 密码只保存 PBKDF2 哈希；登录失败统一提示，不泄露账号是否存在
- 所有日程读写按 `user_id` 过滤，越权访问返回 404
- 生产环境务必修改 `JWT_SECRET`；后端启动时使用默认密钥会打印警告
- 日程数据不进入 Service Worker 缓存；离线时可打开界面，但网络恢复后才能同步
- 上传图片限制类型与大小（默认 3MB），前端会先压缩；图片会发送给百度 OCR 提取文字，识别出的文字再交给 DeepSeek 解析
- 课表图片不会保存在服务器，只用于本次 OCR 识别
- 当前 token 存于 localStorage，适合课程作业 / 个人部署；对 XSS 要求高的场景建议改为 HttpOnly Cookie
