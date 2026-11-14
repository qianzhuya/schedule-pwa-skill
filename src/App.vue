<script setup>
import { nextTick, onMounted, ref, watch } from "vue";
import dayjs from "dayjs";
import ChatPanel from "./components/ChatPanel.vue";
import ScheduleCalendar from "./components/ScheduleCalendar.vue";
import EventEditDialog from "./components/EventEditDialog.vue";
import AuthPage from "./components/AuthPage.vue";
import { useScheduleEvents } from "./composables/useScheduleEvents";
import { useAuth } from "./composables/useAuth";
import { DATETIME_STORAGE } from "./utils/time";
import {
  buildBackup,
  exportBackupFile,
  importBackupEvents,
  parseBackup,
  readFileAsText,
} from "./utils/backup";
import {
  cancelEventNotifications,
  scheduleEventNotificationSync,
} from "./utils/notifications";

const { user, ready, bootstrap, logout } = useAuth();
const {
  events,
  loading,
  refresh,
  reset,
  mergeEvents,
  createEvent,
  updateEvent: updateEventRequest,
  removeEvent,
  migrateLegacyEvents,
} = useScheduleEvents();

const calendarRef = ref(null);
const chatOpenMobile = ref(false);
const dialogOpen = ref(false);
const dialogEvent = ref(null);
const toast = ref("");
// 从桌面小组件跳转过来时带上 ?date=YYYY-MM-DD，登录后自动定位到那天
const initialDate = new URLSearchParams(window.location.search).get("date");
let toastTimer = null;

function notify(message) {
  toast.value = message;
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toast.value = "";
  }, 2400);
}

/* ---------- 启动：恢复登录状态 ---------- */
onMounted(async () => {
  await bootstrap();
  await nextTick();
  if (initialDate) calendarRef.value?.focusDate(initialDate);
});

/* ---------- 登录后加载账号下的日程 ---------- */
watch(user, async (value) => {
  if (!value) {
    reset();
    dialogOpen.value = false;
    return;
  }
  try {
    await refresh();
    if (user.value !== value) return;
    const imported = await migrateLegacyEvents();
    if (imported) notify(`已从本机导入 ${imported} 条旧日程`);
    if (initialDate) {
      await nextTick();
      calendarRef.value?.focusDate(initialDate);
    }
  } catch (error) {
    if (user.value === value) {
      notify(error?.message || "日程加载失败，请稍后重试");
    }
  }
});

function handleLogout() {
  logout();
  // 切换账号后不保留上一个账号的本地提醒
  cancelEventNotifications();
  chatOpenMobile.value = false;
  notify("已退出登录");
}

/* ---------- 原生 App：日程变化后重建本地提醒 ---------- */
watch(
  events,
  (list) => {
    // 未登录（包括退出登录）时不调度；退出时上面会主动清空
    if (!user.value) return;
    scheduleEventNotificationSync(list);
  },
  { deep: true },
);

/* ---------- 数据备份：PWA ↔ App 迁移 ---------- */
async function handleExportBackup() {
  try {
    const backup = buildBackup({ user: user.value, events: events.value });
    const total = backup.events.length + backup.local.legacyEvents.length;
    if (!total) {
      notify("当前没有可导出的日程");
      return;
    }
    await exportBackupFile(backup);
    notify(`已导出 ${total} 条日程备份`);
  } catch (error) {
    notify(error?.message || "导出失败，请稍后再试");
  }
}

async function handleImportBackup(file) {
  try {
    const parsed = parseBackup(await readFileAsText(file));
    if (!parsed.events.length) {
      notify("备份文件里没有可导入的日程");
      return;
    }
    const confirmed = window.confirm(
      `将导入 ${parsed.events.length} 条日程到当前账号，重复的日程会自动跳过。继续吗？`,
    );
    if (!confirmed) return;

    const result = await importBackupEvents(parsed.events, events.value);
    mergeEvents(result.created);
    notify(
      result.imported
        ? `导入完成：新增 ${result.imported} 条，跳过 ${result.skipped} 条`
        : `没有新增日程，${result.skipped} 条已存在`,
    );
  } catch (error) {
    notify(error?.message || "导入失败，请检查备份文件");
  }
}

/* ---------- AI / OCR 日程 ---------- */
function handleEventsCreated(list) {
  const added = mergeEvents(list);
  if (!added.length) return;
  // 对话里已经有确认消息，这里只负责把日历跳到对应日期
  nextTick(() => calendarRef.value?.focusDate(added[0].start));
}

/* ---------- 编辑 / 新建 / 删除 ---------- */
function openEdit(id) {
  const event = events.value.find((item) => item.id === id);
  if (!event) return;
  dialogEvent.value = {
    id: event.id,
    title: event.title,
    start: event.start,
    end: event.end,
    priority: event.extendedProps?.priority || "中",
    remark: event.extendedProps?.remark || "",
  };
  dialogOpen.value = true;
}

function openCreate(date) {
  let start;
  if (date) {
    start = dayjs(date);
    // 月视图点击某天时只有日期，默认安排到上午 9 点
    if (start.hour() === 0 && start.minute() === 0) start = start.hour(9);
  } else {
    start = dayjs().add(1, "hour");
    start = start.minute(Math.ceil(start.minute() / 15) * 15);
  }
  start = start.second(0).millisecond(0);

  dialogEvent.value = {
    title: "",
    start: start.format(DATETIME_STORAGE),
    end: start.add(1, "hour").format(DATETIME_STORAGE),
    priority: "中",
    remark: "",
  };
  dialogOpen.value = true;
}

async function handleSave(payload) {
  try {
    if (dialogEvent.value?.id) {
      await updateEventRequest(dialogEvent.value.id, payload);
      notify("日程已更新");
    } else {
      await createEvent(payload);
      notify("日程已创建");
    }
    dialogOpen.value = false;
  } catch (error) {
    notify(error?.message || "保存失败，请稍后再试");
  }
}

async function handleDelete() {
  if (!dialogEvent.value?.id) return;
  try {
    await removeEvent(dialogEvent.value.id);
    dialogOpen.value = false;
    notify("日程已删除");
  } catch (error) {
    notify(error?.message || "删除失败，请稍后再试");
  }
}

async function handleMove(payload) {
  if (payload.allDay) return;
  try {
    await updateEventRequest(payload.id, {
      start: payload.start,
      end: payload.end,
    });
    notify("时间已调整");
  } catch (error) {
    notify(error?.message || "调整失败，已恢复原时间");
    refresh().catch(() => {});
  }
}
</script>

<template>
  <div
    class="app-safe relative flex h-[100dvh] overflow-hidden bg-[#f4f5fa] text-slate-900"
  >
    <!-- 背景装饰 -->
    <div
      class="pointer-events-none absolute inset-0 overflow-hidden"
      aria-hidden="true"
    >
      <div
        class="absolute -left-32 -top-40 h-[460px] w-[460px] rounded-full bg-indigo-200/40 blur-[110px]"
      />
      <div
        class="absolute -bottom-40 right-[-10%] h-[520px] w-[520px] rounded-full bg-violet-200/40 blur-[130px]"
      />
      <div
        class="absolute left-1/3 top-1/4 h-[260px] w-[260px] rounded-full bg-sky-100/50 blur-[100px]"
      />
    </div>

    <!-- 恢复登录状态中 -->
    <div
      v-if="!ready"
      class="relative flex flex-1 flex-col items-center justify-center gap-3"
    >
      <div
        class="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-lg shadow-indigo-500/25"
      >
        <svg
          viewBox="0 0 24 24"
          class="h-6 w-6"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            d="M8 3v3m8-3v3M4.5 9h15M6 5.5h12A2.5 2.5 0 0 1 20.5 8v9A2.5 2.5 0 0 1 18 19.5H6A2.5 2.5 0 0 1 3.5 17V8A2.5 2.5 0 0 1 6 5.5Z"
          />
        </svg>
      </div>
      <div class="flex items-center gap-2 text-[12px] text-slate-400">
        <span
          class="h-3.5 w-3.5 animate-spin rounded-full border-2 border-indigo-200 border-t-indigo-500"
        />
        正在唤醒拾光日程…
      </div>
    </div>

    <!-- 未登录：登录 / 注册 -->
    <AuthPage v-else-if="!user" />

    <!-- 已登录：日程主界面 -->
    <template v-else>
      <!-- 移动端遮罩 -->
      <Transition name="fade">
        <div
          v-if="chatOpenMobile"
          class="fixed inset-0 z-40 bg-slate-950/30 backdrop-blur-sm lg:hidden"
          @click="chatOpenMobile = false"
        />
      </Transition>

      <!-- 左侧 AI 对话面板（移动端为抽屉） -->
      <aside
        class="fixed inset-y-0 left-0 z-50 flex w-[min(92vw,400px)] flex-col overflow-hidden border-r border-white/70 bg-white/95 shadow-2xl transition-transform duration-300 ease-out lg:static lg:z-auto lg:w-[400px] lg:min-w-[400px] lg:translate-x-0 lg:shadow-none"
        :class="chatOpenMobile ? 'translate-x-0' : '-translate-x-full'"
      >
        <ChatPanel
          :user="user"
          @events-created="handleEventsCreated"
          @close="chatOpenMobile = false"
          @logout="handleLogout"
          @export-backup="handleExportBackup"
          @import-backup="handleImportBackup"
        />
      </aside>

      <!-- 右侧日历主视图 -->
      <main class="relative flex min-w-0 flex-1 flex-col p-2.5 sm:p-4 lg:p-5">
        <ScheduleCalendar
          ref="calendarRef"
          :events="events"
          :loading="loading"
          @select-event="openEdit"
          @new-event="openCreate"
          @move-event="handleMove"
        />
      </main>

      <!-- 移动端打开 AI 面板 -->
      <button
        v-if="!chatOpenMobile"
        type="button"
        class="fab-safe fixed right-4 z-30 flex h-12 items-center gap-2 rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 px-4 text-[13px] font-semibold text-white shadow-xl shadow-indigo-500/30 transition active:scale-95 lg:hidden"
        @click="chatOpenMobile = true"
      >
        <svg
          viewBox="0 0 24 24"
          class="h-[18px] w-[18px]"
          fill="none"
          stroke="currentColor"
          stroke-width="1.9"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z"
          />
          <path
            stroke-linecap="round"
            d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z"
          />
        </svg>
        AI 助手
      </button>

      <!-- 日程编辑弹窗 -->
      <EventEditDialog
        :open="dialogOpen"
        :event="dialogEvent"
        @close="dialogOpen = false"
        @save="handleSave"
        @delete="handleDelete"
      />
    </template>

    <!-- 轻提示 -->
    <Transition name="toast">
      <div
        v-if="toast"
        class="fixed bottom-24 left-1/2 z-[65] flex -translate-x-1/2 items-center gap-2 rounded-full bg-slate-900/90 px-4 py-2.5 text-[12px] font-medium text-white shadow-xl backdrop-blur lg:bottom-8"
      >
        <svg
          viewBox="0 0 20 20"
          class="h-4 w-4 text-emerald-400"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            d="m5 10.5 3.2 3.2L15 6.8"
          />
        </svg>
        {{ toast }}
      </div>
    </Transition>
  </div>
</template>
