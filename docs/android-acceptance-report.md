# Android 打包与功能验收报告

- 日期：2026-11-14
- 分支：`feat/capacitor-app`
- 项目：拾光日程 schedule-pwa-skill
- 执行方式：Claude Code + `capacitor-android-packaging` skill
- 结论：**构建/签名/产物校验通过；真机安装与通知验证被“无设备 + 后端地址未配置”阻塞**

---

## 1. 环境与自动修复

| 项目 | 结果 |
|---|---|
| JDK | 21.0.12（`D:\.java21`） |
| Android Studio | 2026.2.2.8，winget 静默安装成功 |
| Android SDK | `C:\Users\Administrator\AppData\Local\Android\Sdk` |
| cmdline-tools | latest |
| platform-tools | 37.0.1（adb 可用） |
| Android Platform | `android-36` |
| Build-Tools | `36.0.0` |
| Gradle | 8.14.3，已切换腾讯云镜像 + `-bin` 包 |
| 签名 | `D:\keys\shiguang-release.jks`（项目外） |
| 凭据 | `D:\keys\keystore.properties`（项目外，随机密码） |

自动修复记录：

1. 初始无 Android Studio / SDK / adb → winget 安装 Android Studio，脚本安装 SDK。
2. `JAVA_HOME` 指向错误目录 `D:\.java21\java21` → 脚本自动探测 `D:\.java21\bin\java.exe`。
3. Gradle 官方源下载极慢（数分钟仅 1.4MB）→ 切换腾讯云镜像并使用 `-bin`。
4. PowerShell 5.1 读取无 BOM 中文脚本解析失败 → 脚本改为 ASCII/加 BOM。
5. PKCS12 keystore 忽略独立 keypass → 统一 `keyPassword = storePassword`。
6. Gradle daemon 继承 stdout 导致管道命令不退出 → 停止挂起任务，改用独立验签命令。

---

## 2. 步骤结果

| # | 步骤 | 结果 | 说明 |
|---|---|---|---|
| 1 | `npx cap open android` | ✅ 通过 | 安装 Studio 后成功唤起 `android` 工程 |
| 2 | Gradle Sync | ✅ 通过 | `assembleRelease` 完成配置与 246 个任务，`BUILD SUCCESSFUL in 5m 59s` |
| 3 | 生成/配置签名、打包 release APK | ✅ 通过 | 外部 JKS + 注入签名参数，APK 已生成并验签 |
| 4 | adb 安装到真机 | ❌ 阻塞 | `adb devices` 为空；`adb install -r` 返回 `no devices/emulators found` |
| 5 | 真机验证 JSON 备份 / 本地通知 | ❌ 阻塞 | 无真机；后端地址也未配置为可用地址 |
| 6 | 记录报错与优化点 | ✅ 完成 | 见第 5、6 节 |

---

## 3. 构建产物

| 项目 | 值 |
|---|---|
| APK | `android/app/build/outputs/apk/release/app-release.apk` |
| 大小 | 约 3.4 MB |
| SHA-256 | `7477dbc778a3c8c7bc1895afd7eee971ccf2b1693ea092174a3b36ffad97de94` |
| 包名 | `com.qianzhuya.shiguang` |
| 版本 | versionCode 1 / versionName 1.0 |
| SDK | compileSdk 36 / minSdk 24 / targetSdk 36 |
| 签名 | APK Signature Scheme v2：通过 |
| 证书 DN | `CN=Shiguang Schedule, OU=Personal, O=qianzhuya, L=Shanghai, ST=Shanghai, C=CN` |
| 证书 SHA-256 | `834DB4160DF1FF3C8D6DD924903E125B9EBD98DDE937DADA701152B26545470` |

权限（APK 实际内容）：

- `android.permission.INTERNET`
- `android.permission.POST_NOTIFICATIONS`
- `android.permission.SCHEDULE_EXACT_ALARM`
- `android.permission.RECEIVE_BOOT_COMPLETED`

通知组件（APK 实际内容）：

- `TimedNotificationPublisher`
- `LocalNotificationRestoreReceiver`（开机恢复）
- `drawable/ic_stat_schedule` 资源已编入 `resources.arsc`

其他产物校验：

- APK 内 **不存在** `assets/public/sw.js` 和 `manifest.webmanifest`（App 模式正确）
- APK 内 API 地址为安全占位 `https://your-backend.onrender.com`
- 未包含旧地址 `shiguang-api.onrender.com`

---

## 4. 功能验证

### 4.1 JSON 导出 / 导入（PWA 端补偿验证，已通过）

真机不可用，使用 Edge + Playwright 在真实浏览器中执行完整 UI 流程：

| 用例 | 结果 |
|---|---|
| 账号 A 服务端 2 条日程 + 旧版 localStorage 1 条 | ✅ |
| 头像菜单 → 导出数据备份，产生 JSON 文件 | ✅ |
| 导出内容包含 2 条服务端日程 + 1 条旧版本地日程 | ✅ |
| 导出文件不包含 JWT / token 字段 | ✅ |
| 账号 B 通过隐藏文件输入框导入 | ✅ 新增 3 条 |
| 同一文件再次导入 | ✅ 去重，仍为 3 条 |

测试账号：`e2e_a_1794629908154` / `e2e_b_1794629908154`（本地 SQLite 测试数据，可忽略）。
备份样例：`C:\Users\ADMINI~1\AppData\Local\Temp\shiguang-e2e-1794629908154.json`。

> 未验证：Capacitor 原生端的 `Filesystem + Share` 导出路径（需要真机）。

### 4.2 本地通知（静态校验通过，真机未验证）

已确认：

- `LocalNotifications` 插件已同步进 Android 工程
- 通知权限、精确闹钟权限、开机恢复 Receiver 已合并进 APK
- 通知小图标资源已打包
- 代码逻辑：提前 10 分钟、未来 90 天、最多 60 条、日程变化防抖重建、退出登录清空

**未验证**：通知权限弹窗、实际到点弹出、锁屏提醒、精确闹钟设置、国产 ROM 后台限制、重启后恢复。这些必须在真机完成。

### 4.3 后端连通性

| 地址 | 结果 |
|---|---|
| `https://shiguang-api.onrender.com` | ❌ HTTP 401，返回 `c2c-marketplace` 项目，**不是本项目** |
| 本地 `http://127.0.0.1:8000/api/health` | ✅ `{"status":"ok","key_configured":true}` |
| 本地 `http://127.0.0.1:8000/docs` | ✅ HTTP 200 |

> 严重风险：原 `.env.app` 指向的域名属于其他服务。继续使用会把用户登录凭据发送给第三方。已改为 `https://your-backend.onrender.com` 占位，必须在打包前替换为真实后端。

---

## 5. 报错与处理记录

| 报错 | 原因 | 处理 |
|---|---|---|
| `Unable to launch Android Studio. Is it installed?` | 未安装 Studio | winget 安装 Android Studio 2026.2.2.8 |
| `ERROR: JAVA_HOME is set to an invalid directory` | `JAVA_HOME` 多了一层 `java21` | 脚本探测父目录下的 `bin\java.exe` |
| Gradle 发行版下载极慢 | 官方源网络差 | 腾讯云镜像 + `-bin` |
| `keytool 不是内部或外部命令` | JAVA_HOME/bin 不在 PATH | 脚本按候选路径定位 keytool |
| `表达式或语句中包含意外的标记 "Read"` | PowerShell 5.1 读取无 BOM UTF-8 中文脚本 | 脚本改 ASCII + BOM |
| PKCS12 警告 keypass 被忽略 | PKCS12 只使用 storepass | `keyPassword = storePassword` |
| 构建结束但命令不返回 | Gradle daemon 继承 stdout，管道等待 EOF | 停止挂起任务，单独执行验签 |
| `adb.exe: no devices/emulators found` | 无真机连接 | 阻塞，需用户连接设备 |
| 后端 401 / `c2c-marketplace` | 域名被其他项目占用 | 改为占位地址并记录风险 |

---

## 6. 优化点与下一步

### 必须完成（解除阻塞）

1. **连接真机**
   - 手机开启「开发者选项 → USB 调试」
   - 数据线连接后执行 `adb devices`，首次需在手机上允许调试
   - 安装：`powershell -File scripts\build-android-release.ps1 -Install`
2. **配置真实后端**
   - 部署 FastAPI 到独立域名（不要复用 `shiguang-api.onrender.com`）
   - `.env.app` 填真实 HTTPS 地址
   - Render 的 `ALLOWED_ORIGINS` 加 `https://localhost`
   - 重新执行 `npm run build:app && npx cap sync android && scripts\build-android-release.ps1`
3. **真机逐项验收**
   - JSON：PWA 导出 → App 导入同一账号，再导入一次验证去重
   - 通知：创建 2 分钟后的日程（不足 10 分钟会在开始时提醒），锁屏等待
   - 修改/删除日程，确认旧通知被取消
   - 退出登录，确认通知清空
   - 重启手机，确认 `LocalNotificationRestoreReceiver` 恢复提醒

### 建议优化

1. 用 `@capacitor/assets` 替换默认 Capacitor 图标和启动图。
2. 增加一个「发送测试通知（1 分钟后）」调试按钮，便于真机验证。
3. 为通知增加用户可配置提前量（当前硬编码 10 分钟）。
4. 在 CI（GitHub Actions）中缓存 Gradle 并使用镜像，自动产出签名 APK。
5. 每次发布递增 `versionCode`，避免覆盖安装冲突。
6. 后端 SQLite 在 Render 免费实例无持久化，长期使用需磁盘或 PostgreSQL。
7. 原生 JSON 导出目前依赖系统分享面板；可在设置页增加“保存到下载目录”选项。

---

## 7. 复现命令

```powershell
cd D:\schedule-pwa-skill

# 环境（已在本机完成）
powershell -ExecutionPolicy Bypass -File .\scripts\setup-android-sdk.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\generate-android-keystore.ps1

# 构建
npm run build:app
npx cap sync android
powershell -ExecutionPolicy Bypass -File .\scripts\build-android-release.ps1

# 有设备时安装
powershell -ExecutionPolicy Bypass -File .\scripts\build-android-release.ps1 -Install

# 验签
$env:JAVA_HOME='D:\.java21'
& "$env:LOCALAPPDATA\Android\Sdk\build-tools\36.0.0\apksigner.bat" verify --print-certs `
  .\android\app\build\outputs\apk\release\app-release.apk
```

---

## 8. 最终判定

| 判定项 | 结论 |
|---|---|
| Capacitor 工程可构建 | ✅ |
| Release APK 可签名 | ✅ |
| 权限/通知组件打包正确 | ✅ |
| App 模式无 Service Worker | ✅ |
| JSON 备份功能 | ✅ PWA 端 E2E 通过；原生分享路径待真机 |
| 本地通知功能 | ⏸ 静态通过；真机未验证 |
| 真机安装 | ❌ 无设备 |
| 后端可用性 | ❌ 需部署并配置真实地址 |

**当前 APK 不能直接交付使用**：后端地址仍是占位地址，且未经过真机验证。完成上述“必须完成”三项后，再出一版正式 APK。
