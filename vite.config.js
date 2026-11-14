import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";
import { defineConfig, loadEnv } from "vite";
import vue from "@vitejs/plugin-vue";
import tailwindcss from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  // Capacitor 原生包构建（npm run build:app）不注入 Service Worker：
  // WebView 里 SW 会缓存旧资源，导致重新安装后仍是旧界面。
  const isApp = mode === "app";
  // 本地开发 / 预览时后端地址，可用 VITE_API_TARGET 覆盖（例如后端换端口）
  const API_TARGET = (env.VITE_API_TARGET || "http://127.0.0.1:8000").replace(
    /\/+$/,
    "",
  );

  return {
    plugins: [
      vue(),
      tailwindcss(),
      VitePWA({
        // 原生 App 构建禁用插件，避免在 WebView 里注册 Service Worker
        disable: isApp,
        registerType: "autoUpdate",
        injectRegister: "auto",
        includeAssets: ["favicon.svg", "apple-touch-icon.png"],
        manifest: {
          name: "拾光日程 · AI 日程助手",
          short_name: "拾光日程",
          description:
            "用一句自然语言或一张课表照片安排日程，AI 自动解析并同步到日历。",
          lang: "zh-CN",
          theme_color: "#6366f1",
          background_color: "#f4f5fa",
          display: "standalone",
          display_override: ["standalone", "minimal-ui"],
          start_url: "/",
          scope: "/",
          categories: ["productivity", "utilities"],
          icons: [
            {
              src: "/icon-192.png",
              sizes: "192x192",
              type: "image/png",
              purpose: "any",
            },
            {
              src: "/icon-512.png",
              sizes: "512x512",
              type: "image/png",
              purpose: "any",
            },
            {
              src: "/icon-512-maskable.png",
              sizes: "512x512",
              type: "image/png",
              purpose: "maskable",
            },
          ],
          // 安卓长按桌面图标 → 小组件快捷方式
          shortcuts: [
            {
              name: "今日日程小组件",
              short_name: "今日小组件",
              description: "快速查看今天的日程",
              url: "/widget.html?tab=today",
              icons: [
                {
                  src: "/icon-192.png",
                  sizes: "192x192",
                  type: "image/png",
                },
              ],
            },
            {
              name: "本周日程小组件",
              short_name: "本周小组件",
              description: "快速查看本周的日程",
              url: "/widget.html?tab=week",
              icons: [
                {
                  src: "/icon-192.png",
                  sizes: "192x192",
                  type: "image/png",
                },
              ],
            },
          ],
        },
        workbox: {
          cleanupOutdatedCaches: true,
          globPatterns: ["**/*.{js,css,html,svg,png,ico,woff2,webmanifest}"],
          navigateFallback: "/index.html",
          navigateFallbackDenylist: [/^\/api\//],
          // 日程属于个人数据，不放进 Service Worker 缓存
          navigationPreload: false,
        },
      }),
      // widget.html 已手写小组件 manifest，移除插件注入的主 manifest 链接
      {
        name: "widget-only-manifest",
        enforce: "post",
        transformIndexHtml(html, ctx) {
          const filename = String(ctx.filename || "").replace(/\\/g, "/");
          if (!filename.endsWith("/widget.html")) return html;
          return html.replace(
            /<link rel="manifest" href="\/manifest\.webmanifest">\s*/g,
            "",
          );
        },
        // 插件注入 manifest 的时机晚于 transformIndexHtml，构建后再清理一次
        closeBundle() {
          const widgetFile = fileURLToPath(
            new URL("./dist/widget.html", import.meta.url),
          );
          if (!existsSync(widgetFile)) return;
          const html = readFileSync(widgetFile, "utf8");
          const cleaned = html.replace(
            /<link rel="manifest" href="\/manifest\.webmanifest">\s*/g,
            "",
          );
          if (cleaned !== html) writeFileSync(widgetFile, cleaned);
        },
      },
    ],
    build: {
      rollupOptions: {
        input: {
          main: fileURLToPath(new URL("./index.html", import.meta.url)),
          widget: fileURLToPath(new URL("./widget.html", import.meta.url)),
        },
      },
    },
    server: {
      host: "0.0.0.0",
      port: 5173,
      // 本地开发时把 /api 代理到 FastAPI，前端无需写后端地址
      proxy: {
        "/api": {
          target: API_TARGET,
          changeOrigin: true,
        },
      },
    },
    preview: {
      host: "0.0.0.0",
      port: 4173,
      // 本地预览构建产物时同样把 /api 代理到 FastAPI
      proxy: {
        "/api": {
          target: API_TARGET,
          changeOrigin: true,
        },
      },
    },
  };
});
