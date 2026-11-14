import dayjs from "dayjs";
import { Capacitor } from "@capacitor/core";
import { LocalNotifications } from "@capacitor/local-notifications";

/**
 * 原生 App 的本地日程提醒。
 * - Web/PWA 下所有函数都是空操作（浏览器通知需要服务端推送，不在本模块范围）
 * - 每次日程列表变化后重新调度，避免旧提醒残留
 * - Android 12+ 精确闹钟权限由插件声明；被系统限制时会退化为非精确提醒
 */
const CHANNEL_ID = "schedule-reminders";
const REMIND_MINUTES_BEFORE = 10;
const LOOKAHEAD_DAYS = 90;
const MAX_SCHEDULED = 60;
const EVENT_NOTIFICATION_ID_START = 1000;
const EVENT_NOTIFICATION_ID_END = 2000;

let syncTimer = null;
let permissionRequested = false;
let channelReady = false;

export function isNativeApp() {
  return Capacitor.isNativePlatform();
}

/** 只在原生端申请一次通知权限；拒绝后本次会话不再打扰 */
export async function ensureNotificationPermission() {
  if (!isNativeApp()) return false;
  try {
    const current = await LocalNotifications.checkPermissions();
    if (current.display === "granted") return true;
    if (permissionRequested) return false;
    permissionRequested = true;
    const result = await LocalNotifications.requestPermissions();
    return result.display === "granted";
  } catch {
    return false;
  }
}

async function ensureChannel() {
  if (channelReady || Capacitor.getPlatform() !== "android") return;
  try {
    await LocalNotifications.createChannel({
      id: CHANNEL_ID,
      name: "日程提醒",
      description: "日程开始前的提醒",
      importance: 4,
      visibility: 1,
      vibration: true,
    });
    channelReady = true;
  } catch {
    // 渠道已存在或系统版本不支持时忽略
  }
}

async function cancelEventNotificationsInternal() {
  const pending = await LocalNotifications.getPending();
  const ours = pending.notifications
    .filter(
      (notification) =>
        notification.id >= EVENT_NOTIFICATION_ID_START &&
        notification.id < EVENT_NOTIFICATION_ID_END,
    )
    .map((notification) => ({ id: notification.id }));
  if (ours.length) await LocalNotifications.cancel({ notifications: ours });
}

/** 退出登录 / 切换账号时清空提醒，不触发权限弹窗 */
export async function cancelEventNotifications() {
  if (!isNativeApp()) return;
  try {
    await cancelEventNotificationsInternal();
  } catch {
    // 忽略取消失败，下次同步还会重试
  }
}

function buildNotification(event, id) {
  const start = dayjs(event.start);
  if (!start.isValid()) return null;

  const startAt = start.valueOf();
  const now = Date.now();
  if (startAt <= now) return null;

  // 默认提前 10 分钟；如果创建时已经不足 10 分钟，则在开始时提醒
  let at = startAt - REMIND_MINUTES_BEFORE * 60 * 1000;
  if (at <= now) at = startAt;
  if (at <= now) return null;

  const remark = String(event.extendedProps?.remark || "").trim();
  return {
    id,
    title: `日程提醒：${event.title}`,
    body: remark
      ? `${start.format("HH:mm")} 开始 · ${remark}`
      : `${start.format("HH:mm")} 开始`,
    schedule: { at: new Date(at), allowWhileIdle: true },
    channelId: CHANNEL_ID,
    smallIcon: "ic_stat_schedule",
    iconColor: "#6366f1",
    extra: { eventId: event.id },
  };
}

/** 全量重建未来 90 天内的提醒（最多 60 条） */
export async function syncEventNotifications(events) {
  if (!isNativeApp()) return 0;
  const granted = await ensureNotificationPermission();
  if (!granted) return 0;

  try {
    await ensureChannel();
    await cancelEventNotificationsInternal();

    const now = Date.now();
    const cutoff = dayjs().add(LOOKAHEAD_DAYS, "day").valueOf();
    const upcoming = (Array.isArray(events) ? events : [])
      .filter((event) => {
        const start = dayjs(event.start);
        return start.isValid() && start.valueOf() > now && start.valueOf() < cutoff;
      })
      .sort((a, b) => dayjs(a.start).valueOf() - dayjs(b.start).valueOf())
      .slice(0, MAX_SCHEDULED);

    const notifications = upcoming
      .map((event, index) =>
        buildNotification(event, EVENT_NOTIFICATION_ID_START + index),
      )
      .filter(Boolean);

    for (let i = 0; i < notifications.length; i += 50) {
      await LocalNotifications.schedule({
        notifications: notifications.slice(i, i + 50),
      });
    }
    return notifications.length;
  } catch {
    return 0;
  }
}

/** 日程变化后防抖同步，避免拖拽时连续重排通知 */
export function scheduleEventNotificationSync(events) {
  if (!isNativeApp()) return;
  clearTimeout(syncTimer);
  syncTimer = setTimeout(() => {
    syncEventNotifications(events).catch(() => {});
  }, 400);
}
