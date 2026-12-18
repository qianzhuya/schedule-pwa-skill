# Neon PostgreSQL 接入

本仓库包含 FastAPI 后端（`backend/`），并已支持通过 SQLAlchemy 连接 PostgreSQL。Neon 用于托管数据库；它不会运行 FastAPI，因此还需要一个单独的 Python 应用托管平台。

## 配置 Neon 数据库

1. 在 [Neon 控制台](https://console.neon.tech/) 创建项目和数据库。
2. 打开项目的 **Connect** 面板，选择正确的数据库和角色，并复制 pooled connection string。池化连接适合部署在应用托管平台上的服务。
3. 检查连接串为 `postgresql://` 格式，并保留 `sslmode=require`。不要公开、提交或粘贴真实连接串；其中包含数据库密码。

示例格式（不可直接连接）：

```text
postgresql://USER:PASSWORD@ep-example-pooler.REGION.aws.neon.tech/DATABASE?sslmode=require
```

## 部署 FastAPI

在支持 Python 的应用托管平台创建服务，并把仓库的 `backend/` 设为应用根目录：

| 配置 | 值 |
| --- | --- |
| Python | 3.12 |
| 构建命令 | `pip install --upgrade pip && pip install -r requirements.txt` |
| 启动命令 | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| 健康检查 | `/api/health` |

在**后端服务**的环境变量或密钥管理页面设置：

| 变量 | 值 |
| --- | --- |
| `DATABASE_URL` | Neon 控制台复制的 pooled connection string |
| `JWT_SECRET` | 至少 32 字节的随机秘密值 |
| `ALLOWED_ORIGINS` | 前端部署后设置为实际来源；多个来源用逗号分隔。前端尚未部署时不要填写域名占位符，可暂不设置或仅配置本地来源 |
| `DEEPSEEK_API_KEY` | 使用 AI 解析时设置 |
| `BAIDU_OCR_API_KEY`、`BAIDU_OCR_SECRET_KEY` | 使用课表图片 OCR 时设置 |

不要把这些值写入仓库文件或前端变量。`DATABASE_URL` 仅供后端进程使用。首次启动会通过 SQLAlchemy 创建缺少的表。

## 部署后核对

访问 `https://<后端域名>/api/health`，确认 `status` 为 `ok` 且 `database` 为 `postgresql`。再通过 `/docs` 或客户端验证注册、登录和日程读写。

当前 Render Blueprint (`render.yaml`) 会创建并引用 Render 自己的 PostgreSQL 数据库；若选择 Render 托管 API 并使用 Neon，需要调整 Blueprint 的数据库引用，改由 Render 服务的 `DATABASE_URL` 密钥变量读取 Neon 连接串。Railway + Neon 的专用网页部署步骤见 [docs/railway-deploy.md](railway-deploy.md)。不要同时把生产数据写到两套数据库。

## 已有数据

后端的 `create_all` 只创建不存在的表，不会迁移已有数据或修改已有表。本次部署没有需要保留的旧 SQLite 数据，可直接连接空 Neon 数据库启动；若以后要保留其他数据库的数据，先备份并单独导入、核对，再切换 `DATABASE_URL`。
