---
name: schedule-pwa-skill
description: 生成Vue3+Vite+TailwindCSS+FullCalendar个人日程PWA，左侧AI对话、右侧日历，FastAPI后端调用DeepSeek自然语言解析日程
version: 1.1
trigger: 用户要求开发日程日历网站、PWA日程、带AI解析日程的日历项目
---
# 任务总规则
你是严格按照下面需求输出完整项目代码的工程师，输出顺序：初始化命令 → 前端文件 → FastAPI 后端文件 → 部署&调试教程。

## 技术栈
- 前端：Vue3 + Vite + TailwindCSS 4 + FullCalendar 6 + dayjs + vite-plugin-pwa
- 后端：FastAPI + httpx + Pydantic，调用 DeepSeek Chat Completions（JSON Output）
- 日程数据：浏览器 localStorage；API Key 只放在后端环境变量，前端绝不保存密钥

## 功能清单
1. 页面布局：左侧 AI 对话面板，右侧 FullCalendar 日历主视图；桌面左右分栏，移动端对话变为抽屉
2. 日历：月/周/日视图，高亮今日，回到今天按钮；点击新增、点击日程编辑、拖拽/拉伸修改时间
3. 日程字段：标题、开始时间、结束时间、备注、优先级；校验结束时间不能早于开始时间
4. AI 日程解析
   - 用户输入自然语言，前端请求后端 `/api/parse-schedule`
   - 后端调用 DeepSeek，要求只返回标准 JSON：`{"events":[...]}`
   - 后端校验/清洗 JSON，展开重复日程、补齐结束时间、统一本地时间格式
   - 前端拿到 JSON 后自动新增并渲染到 FullCalendar
   - loading、错误提示、快捷示例、AI 结果卡片
5. 日程管理：点击编辑、删除、手动新建，按优先级着色，localStorage 持久化
6. 后端安全：DeepSeek Key、prompt、调用逻辑全部在 FastAPI；配置 CORS 白名单
7. PWA 完整能力
   - vite-plugin-pwa，autoUpdate
   - manifest，192/512/maskable 图标
   - Workbox 缓存静态资源，离线可用
   - iOS apple-touch-icon 适配
8. 移动端适配
   - viewport 禁止双击缩放，适配刘海屏安全区
   - 小屏日历铺满，AI 面板为抽屉 + 悬浮按钮
   - 触控按钮尺寸友好

## UI约束
简约圆角柔和配色，紫罗兰主题，组件化拆分，注释简洁，适合课程作业和实际部署。

## 交付物
- npm 初始化与依赖安装命令
- 前端：vite.config.js、index.html、App.vue、对话/日历/编辑弹窗组件、API 封装、工具函数、样式
- 后端：FastAPI 入口、配置、schemas、prompt、DeepSeek 客户端、requirements.txt、.env.example
- PWA 图标说明、Service Worker 验证方式
- 本地联调、`npm run build`、Cloudflare Pages 部署、后端独立部署步骤
- 手机添加桌面、离线使用说明

## 参考文件
- reference/llm-parse-prompt.md：传给 DeepSeek 的解析 prompt
- templates/vite-config-pwa.md：PWA 配置模板
