import dayjs from "dayjs";

/**
 * 旧版本（纯浏览器 localStorage）的日程存储键。
 * PWA 与 Capacitor App 的 WebView 存储互相隔离，导出/导入时用它兜底迁移。
 */
export const LEGACY_EVENTS_KEY = "shiguang.schedule.events.v1";

export function readLegacyEvents() {
  try {
    const raw = localStorage.getItem(LEGACY_EVENTS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (item) => item?.title && item?.start && dayjs(item.start).isValid(),
    );
  } catch {
    return [];
  }
}

export function clearLegacyEvents() {
  try {
    localStorage.removeItem(LEGACY_EVENTS_KEY);
  } catch {
    // 隐私模式 / 存储被禁用时忽略
  }
}
