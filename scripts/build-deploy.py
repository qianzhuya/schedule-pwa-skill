"""打印本项目常用的构建与部署命令。"""

print("=== 前端构建 ===")
print("npm install")
print("npm run build        # 产物在 dist/")
print("npm run preview      # 本地验证 PWA / Service Worker")

print("\n=== Cloudflare Pages ===")
print("构建命令：npm run build")
print("输出目录：dist")
print("环境变量：VITE_API_BASE_URL=https://your-api.example.com")
print("Node 版本：22")

print("\n=== 后端（FastAPI） ===")
print("cd backend")
print("python -m venv .venv")
print(".venv\\Scripts\\activate")
print("pip install -r requirements.txt")
print("uvicorn app.main:app --host 0.0.0.0 --port 8000")

print("\n=== 部署后别忘了 ===")
print("在 backend/.env 的 ALLOWED_ORIGINS 中加入 Cloudflare Pages 域名")
