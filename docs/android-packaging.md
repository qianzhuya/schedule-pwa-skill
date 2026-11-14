# 拾光日程 · Capacitor Android 打包与更新手册

> 本次实际打包/验收结果见 [`android-acceptance-report.md`](android-acceptance-report.md)。

## 1. 项目参数

| 项目 | 值 |
|---|---|
| appId | `com.qianzhuya.shiguang` |
| appName | 拾光日程 |
| Capacitor | 8.x |
| compileSdk / targetSdk | 36 |
| minSdk | 24（Android 7.0） |
| Gradle | 8.14.3 |
| JDK | 21 |
| WebView 源 | `https://localhost` |
| 分支 | `feat/capacitor-app` |

环境要求：JDK 21、最新版 Android Studio（含 Android SDK Platform 36、Build-Tools、Platform-Tools）。

---

## 2. 首次准备

```powershell
cd D:\schedule-pwa-skill
npm install
npm run build:app
npx cap sync android
npx cap open android
```

- `build:app` = `vite build --mode app`，使用 `.env.app` 的 API 地址，**不会**生成 Service Worker。
- PWA 仍使用 `npm run build`，会生成 `sw.js` 和 `manifest.webmanifest`。
- 不要把 PWA 构建产物同步进 Android：每次同步前先执行 `npm run build:app`。

### 自动化脚本

```powershell
# 安装 cmdline-tools + platform-tools + Android 36 + build-tools 36
powershell -ExecutionPolicy Bypass -File .\scripts\setup-android-sdk.ps1

# 生成项目外签名（随机密码，写入 D:\keys\keystore.properties）
powershell -ExecutionPolicy Bypass -File .\scripts\generate-android-keystore.ps1

# 构建 release APK；加 -Install 可在检测到设备时自动 adb install -r
powershell -ExecutionPolicy Bypass -File .\scripts\build-android-release.ps1
```

> Gradle 发行版已切换到腾讯云镜像（`android/gradle/wrapper/gradle-wrapper.properties`），国内下载更快。

---

## 3. 后端地址（最容易出错）

App 里的 `localhost` 指手机自己，**不能**作为后端地址。

| 运行场景 | VITE_API_BASE_URL |
|---|---|
| 真机 + Render/公网后端 | `https://your-backend.onrender.com`（换成你自己部署的域名） |
| Android 模拟器 + 电脑本地后端 | `http://10.0.2.2:8000`（需额外允许明文流量） |
| 真机 + 电脑局域网后端 | `https://192.168.x.x:8000`（自签证书手机不信任，不推荐） |

> ⚠️ 不要把 `shiguang-api.onrender.com` 当作本项目后端：该域名已被其他服务占用，登录请求会把凭据发给第三方。

正式 App 只接受 HTTPS。`.env.app` 修改后必须重新 `npm run build:app && npx cap sync android`。

后端 CORS 必须放行 WebView 源：

```
ALLOWED_ORIGINS=https://localhost,capacitor://localhost,https://你的前端域名
```

Render 的环境变量会覆盖 `config.py` 的默认值，部署后记得手动加。

---

## 4. 签名（JKS）

密钥文件放在项目外部，例如 `D:\keys\`，项目已忽略 `*.jks` / `*.keystore`。

```powershell
mkdir D:\keys -Force
keytool -genkeypair -v `
  -keystore D:\keys\shiguang-release.jks `
  -alias shiguang `
  -keyalg RSA -keysize 2048 -validity 10000
```

要求：

- keystore 密码、alias、密码单独记录并备份；丢失后无法覆盖升级。
- 同一个 App 的所有版本必须使用同一个 keystore。
- 不要把 keystore、密码写进仓库或 `capacitor.config.json`。

### 构建 release APK

Gradle 读取密钥参数需要 `android/keystore.properties`（该文件应保持在项目外或本地忽略）。最简单的方式是用 Android Studio：

1. `npx cap open android`
2. Build → Generate Signed App Bundle / APK
3. 选择 APK → 选择 `D:\keys\shiguang-release.jks` → 填 alias/密码
4. 构建类型选 `release`

产物路径：

```
android/app/build/outputs/apk/release/app-release.apk
```

如果需要命令行构建，把 keystore 参数放进 `android/key.properties`，在 `android/app/build.gradle` 里读取；**不要把该文件提交到 Git**。

---

## 5. 安装与更新

```powershell
# 检查设备
adb devices

# 首次安装 / 覆盖升级（保留数据）
adb install -r android\app\build\outputs\apk\release\app-release.apk

# 查看日志（排查白屏、网络、权限）
adb logcat -s Capacitor:V CapacitorPlugin:V chromium:V
```

- `adb` 通常在 `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`。
- 覆盖安装要求签名一致；签名变了只能卸载重装，**App 数据会丢失**。
- 卸载前先在 App 内「导出数据备份」。

### 代码更新后

```powershell
cd D:\schedule-pwa-skill
npm run build:app
npx cap sync android
```

然后在 Android Studio 重新 Build APK；或命令行：

```powershell
cd android
.\gradlew.bat assembleRelease
```

只改原生配置（Manifest、drawable）时也需要 `npx cap sync android`。

---

## 6. PWA 与 App 存储隔离

| 容器 | origin | localStorage |
|---|---|---|
| PWA / 浏览器 | `https://你的前端域名` | 独立 |
| Android App | `https://localhost` | 独立 |
| iOS App | `capacitor://localhost` | 独立 |

后果：

- 登录 token、旧版本地日程**不会**自动带过去，需要在 App 里重新登录。
- 账号下的日程保存在后端，登录同一账号即可自动同步。
- 旧版本 `shiguang.schedule.events.v1` 的本地日程通过备份文件迁移。

### 备份迁移步骤

1. 在旧容器（如 PWA）头像菜单 →「导出数据备份」，得到 `shiguang-backup-*.json`。
2. 新容器（App）登录同一账号 → 头像菜单 →「导入数据备份」。
3. 导入按「标题 + 开始时间 + 结束时间」去重，可重复导入。
4. 备份文件包含日程正文，**不含密码和 JWT**；不要公开分享。

---

## 7. 本地通知

实现位置：`src/utils/notifications.js`。

- 仅在 Capacitor 原生端生效；PWA 中为空操作。
- 日程开始前 10 分钟提醒；创建时不足 10 分钟则在开始时提醒。
- 每次日程列表变化后防抖 400ms，全量重建未来 90 天内最多 60 条提醒。
- 退出登录会清空提醒，避免串账号。
- 通知渠道：`schedule-reminders`；小图标：`ic_stat_schedule`。
- 插件已自动合并 `POST_NOTIFICATIONS`、`SCHEDULE_EXACT_ALARM`、`RECEIVE_BOOT_COMPLETED` 权限和开机恢复 Receiver。

需要用户确认的系统设置：

1. Android 13+：首次登录时允许通知。
2. Android 12+：设置 → 应用 → 拾光日程 → 闹钟和提醒 → 允许。
3. 国产 ROM（MIUI/EMUI/ColorOS）：关闭电池优化、允许自启动，否则后台提醒可能延迟。
4. 重启手机后插件会自动恢复提醒；打开 App 刷新日程也会重新同步。

---

## 8. 常见问题

| 现象 | 排查 |
|---|---|
| 白屏 / 旧界面 | 同步前没执行 `npm run build:app`；或 PWA 的 SW 被带进 App。检查 `dist` 中不应有 `sw.js` |
| 请求失败 / 网络错误 | `.env.app` 是否仍是 localhost；后端是否 HTTPS；CORS 是否包含 `https://localhost` |
| 登录后日程为空 | 是否登录了同一账号；`VITE_API_BASE_URL` 是否正确 |
| 通知不弹 | 通知权限、精确闹钟权限、电池优化；`adb logcat` 查看 LocalNotifications 日志 |
| 覆盖安装失败 | 签名不一致；先导出备份再卸载重装 |
| Gradle Sync 失败 | JDK 是否为 21；SDK 36 是否安装；代理是否可用 |
| 分享导出失败 | 确认 `@capacitor/share`、`@capacitor/filesystem` 已 `cap sync`；文件在 Cache 目录 |

---

## 9. 发布清单

- [ ] `.env.app` 指向生产 HTTPS 后端
- [ ] 后端 `ALLOWED_ORIGINS` 含 `https://localhost`
- [ ] `npm run build:app` 产物中无 `sw.js`
- [ ] `npx cap sync android`
- [ ] 用固定 keystore 打 release APK
- [ ] 真机覆盖安装验证：登录、AI 解析、通知、导出/导入
- [ ] 导出一次备份并保存到项目外
