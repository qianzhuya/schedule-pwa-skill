import { computed, ref } from "vue";
import dayjs from "dayjs";
import { getPriorityStyle, normalizePriority } from "../utils/priority";
import { toLocalISO } from "../utils/time";
import {
  createEvent as createEventRequest,
  createEventsBulk,
  deleteEvent as deleteEventRequest,
  listEvents,
  updateEvent as updateEventRequest,
} from "../api/schedule";

// 旧版本把日程存在浏览器里，登录后可一次性迁移到账号下
const LEGACY_KEY = "shiguang.schedule.events.v1";

function uid() {
  if (typeof crypto !== "undefined" && crypto.randomUUID)
    return crypto.randomUUID();
  return `event-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

/** 把后端数据转换成 FullCalendar 事件对象 */
function decorate(raw) {
  const priority = normalizePriority(raw.priority);
  const style = getPriorityStyle(priority);
  return {
    id: raw.id != null ? String(raw.id) : uid(),
    title: String(raw.title || "未命名日程").trim() || "未命名日程",
    start: raw.start,
    end: raw.end,
    allDay: false,
    backgroundColor: style.bg,
    borderColor: style.accent,
    textColor: style.text,
    extendedProps: {
      remark: String(raw.remark || ""),
      priority,
      source: raw.source || "manual",
      accent: style.accent,
      bg: style.bg,
      text: style.text,
    },
  };
}

function sortByStart(list) {
  return [...list].sort((a, b) => String(a.start).localeCompare(String(b.start)));
}

function readLegacyEvents() {
  try {
    const raw = localStorage.getItem(LEGACY_KEY);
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

/** 日程数据源：全部读写走后端 API，按登录账号隔离。 */
export function useScheduleEvents() {
  const events = ref([]);
  const loading = ref(false);
  const error = ref("");
  // 请求序号：切换账号 / 并发刷新时丢弃过期响应
  let requestSeq = 0;

  const count = computed(() => events.value.length);

  function reset() {
    requestSeq += 1;
    events.value = [];
    loading.value = false;
    error.value = "";
  }

  async function refresh(params) {
    const seq = ++requestSeq;
    loading.value = true;
    try {
      const data = await listEvents(params);
      if (seq !== requestSeq) return;
      events.value = sortByStart((Array.isArray(data) ? data : []).map(decorate));
      error.value = "";
    } catch (err) {
      if (seq === requestSeq) error.value = err?.message || "日程加载失败";
      throw err;
    } finally {
      if (seq === requestSeq) loading.value = false;
    }
  }

  /** AI / OCR 返回的日程已经由后端保存，这里只合并进本地列表 */
  function mergeEvents(list) {
    const incoming = (Array.isArray(list) ? list : [])
      .filter((item) => item?.title && item?.start)
      .map(decorate);
    if (!incoming.length) return [];

    const merged = new Map(events.value.map((event) => [event.id, event]));
    for (const event of incoming) merged.set(event.id, event);
    events.value = sortByStart([...merged.values()]);
    return incoming;
  }

  async function createEvent(payload) {
    const saved = decorate(await createEventRequest(payload));
    events.value = sortByStart([...events.value, saved]);
    return saved;
  }

  async function updateEvent(id, patch) {
    // 先在本地更新，FullCalendar 拖拽后不会跳动；失败时再回滚
    const snapshot = events.value;
    const target = snapshot.find((event) => event.id === String(id));
    if (target) {
      const merged = {
        ...target,
        ...patch,
        extendedProps: { ...target.extendedProps, ...(patch.extendedProps || {}) },
      };
      if (patch.priority) {
        const style = getPriorityStyle(patch.priority);
        merged.backgroundColor = style.bg;
        merged.borderColor = style.accent;
        merged.textColor = style.text;
        merged.extendedProps.priority = patch.priority;
        merged.extendedProps.accent = style.accent;
        merged.extendedProps.bg = style.bg;
        merged.extendedProps.text = style.text;
      }
      events.value = events.value.map((event) =>
        event.id === String(id) ? merged : event,
      );
    }

    try {
      const saved = decorate(await updateEventRequest(id, patch));
      events.value = sortByStart(
        events.value.map((event) =>
          event.id === String(id) ? saved : event,
        ),
      );
      return saved;
    } catch (err) {
      events.value = snapshot;
      throw err;
    }
  }

  async function removeEvent(id) {
    const snapshot = events.value;
    events.value = events.value.filter((event) => event.id !== String(id));
    try {
      await deleteEventRequest(id);
    } catch (err) {
      events.value = snapshot;
      throw err;
    }
  }

  /** 账号下还没有日程时，把旧版 localStorage 里的日程导入一次 */
  async function migrateLegacyEvents() {
    if (events.value.length) return 0;
    const legacy = readLegacyEvents();
    if (!legacy.length) return 0;

    const payload = legacy.map((item) => ({
      title: item.title,
      start: toLocalISO(item.start),
      end: toLocalISO(item.end || dayjs(item.start).add(1, "hour")),
      remark: item.remark || "",
      priority: item.priority || "中",
    }));

    try {
      const created = await createEventsBulk(payload);
      mergeEvents(created);
      localStorage.removeItem(LEGACY_KEY);
      return Array.isArray(created) ? created.length : 0;
    } catch {
      // 导入失败时保留本地数据，下次登录还会再尝试
      return 0;
    }
  }

  return {
    events,
    count,
    loading,
    error,
    refresh,
    reset,
    mergeEvents,
    createEvent,
    updateEvent,
    removeEvent,
    migrateLegacyEvents,
  };
}
