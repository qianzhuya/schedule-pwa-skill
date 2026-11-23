"""Vercel Serverless 入口：把 backend/app 的 FastAPI 实例暴露给 Vercel。

部署方式：
- Vercel 项目根目录 = 本仓库根目录
- 该文件会被 @vercel/python 识别为 ASGI 应用（变量名必须是 app）
- 业务代码仍然在 backend/ 下，这里只做路径注入，不改动原后端结构
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

# 注意：必须在 sys.path 处理好之后再导入
from app.main import app  # noqa: E402
