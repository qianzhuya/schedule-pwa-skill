import dayjs from "dayjs";
import { Capacitor } from "@capacitor/core";
import { Directory, Filesystem } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";
import { createEventsBulk } from "../api/schedule";
import { normalizePriority } from "./priority";
import { toLocalISO } from "./time";
import { readLegacyEvents } from "./legacyStorage";

/**
 * 数据备份格式版本。导入时只接受 <= 当前版本的文件。
 * v1：账号日程 + 旧版本 localStorage 日程；不包含登录令牌。
 */
export const BACKUP_VERSION = 1;
const BACKUP_APP = "shiguang-schedule";
// 后端 /api/events/bulk 单次最多 200 条，留出余量分批导入
const IMPORT_CHUNK_SIZE = 100;

export function isNativeApp() {
  return Capacitor.isNativePlatform();
}

function calendarEventKey(event) {
  return [
    String(event.title || "").trim(),
    toLocalISO(event.start),
    toLocalISO(event.end || event.start),
  ].join("|");
}

function payloadEventKey(event) {
  return [event.title, event.start, event.end].join("|");
}

/** 生成可持久化的备份对象（不包含密码 / JWT） */
export function buildBackup({ user, events }) {
  return {
    app: BACKUP_APP,
    version: BACKUP_VERSION,
    exportedAt: new Date().toISOString(),
    platform: isNativeApp() ? "capacitor" : "web",
    user: user?.username || "",
    events: (Array.isArray(events) ? events : []).map((event) => ({
      title: event.title,
      start: toLocalISO(event.start),
      end: toLocalISO(event.end || event.start),
      remark: event.extendedProps?.remark || "",
      priority: normalizePriority(event.extendedProps?.priority),
    })),
    // PWA 与 App 的 WebView 存储互相隔离，旧版本地日程也要一并带走
    local: {
      legacyEvents: readLegacyEvents(),
    },
  };
}

function sanitizeEvent(raw) {
  const title = String(raw?.title ?? "")
    .trim()
    .slice(0, 80);
  if (!title) return null;

  const start = dayjs(raw?.start);
  if (!start.isValid()) return null;

  // 注意：dayjs(undefined) 会返回当前时间，必须先判断字段是否存在
  let end = raw?.end ? dayjs(raw.end) : null;
  if (!end || !end.isValid() || !end.isAfter(start)) {
    end = start.add(1, "hour");
  }

  return {
    title,
    start: toLocalISO(start),
    end: toLocalISO(end),
    remark: String(raw?.remark ?? "")
      .trim()
      .slice(0, 300),
    priority: normalizePriority(raw?.priority),
  };
}

/** 解析并校验备份文件；同时兼容直接给数组的旧格式 */
export function parseBackup(text) {
  let data;
  try {
    data = typeof text === "string" ? JSON.parse(text) : text;
  } catch {
    throw new Error("文件不是有效的 JSON，请选择拾光日程导出的备份文件。");
  }

  if (Array.isArray(data)) data = { events: data };
  if (!data || typeof data !== "object") {
    throw new Error("备份文件格式不正确。");
  }

  const version = Number(data.version || 1);
  if (version > BACKUP_VERSION) {
    throw new Error("备份文件来自更新版本的 App，请先升级后再导入。");
  }

  const mainEvents = Array.isArray(data.events) ? data.events : [];
  const legacy = Array.isArray(data.local?.legacyEvents)
    ? data.local.legacyEvents
    : Array.isArray(data.legacyEvents)
      ? data.legacyEvents
      : [];

  const seen = new Set();
  const events = [];
  for (const raw of [...mainEvents, ...legacy]) {
    const event = sanitizeEvent(raw);
    if (!event) continue;
    const key = payloadEventKey(event);
    if (seen.has(key)) continue;
    seen.add(key);
    events.push(event);
  }

  return {
    version,
    exportedAt: data.exportedAt || "",
    platform: data.platform || "",
    user: data.user || "",
    events,
  };
}

/** 兼容较旧 Android WebView：优先用 File.text()，否则退回 FileReader */
export function readFileAsText(file) {
  if (file && typeof file.text === "function") return file.text();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("读取备份文件失败"));
    reader.readAsText(file, "utf-8");
  });
}

function toBase64(text) {
  const bytes = new TextEncoder().encode(text);
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

function downloadInBrowser(json, filename) {
  const blob = new Blob([json], { type: "application/json;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * 导出备份文件。
 * Web/PWA 走浏览器下载；Capacitor App 写入缓存目录后调用系统分享，
 * 这样 Android WebView 里也能把文件保存到"下载"或发送到其他设备。
 */
export async function exportBackupFile(backup) {
  const json = JSON.stringify(backup, null, 2);
  const filename = `shiguang-backup-${dayjs().format("YYYYMMDD-HHmmss")}.json`;

  if (!isNativeApp()) {
    downloadInBrowser(json, filename);
    return filename;
  }

  const written = await Filesystem.writeFile({
    path: filename,
    data: toBase64(json),
    directory: Directory.Cache,
    recursive: true,
  });

  await Share.share({
    title: "拾光日程备份",
    dialogTitle: "导出日程备份",
    files: [written.uri],
  });

  return filename;
}

/** 把备份里的日程导入当前账号，按「标题 + 开始 + 结束」去重 */
export async function importBackupEvents(events, existingEvents = []) {
  const existingKeys = new Set(existingEvents.map(calendarEventKey));
  const fresh = events.filter((event) => !existingKeys.has(payloadEventKey(event)));
  const skipped = events.length - fresh.length;

  const created = [];
  for (let i = 0; i < fresh.length; i += IMPORT_CHUNK_SIZE) {
    const chunk = fresh.slice(i, i + IMPORT_CHUNK_SIZE);
    const saved = await createEventsBulk(chunk);
    if (Array.isArray(saved)) created.push(...saved);
  }

  return { imported: created.length, skipped, created };
}
