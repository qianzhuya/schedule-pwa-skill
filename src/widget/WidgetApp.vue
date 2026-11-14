<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import dayjs from "dayjs";
import { listEvents } from "../api/schedule";
import { useAuth } from "../composables/useAuth";
import { getPriorityStyle } from "../utils/priority";
import "../utils/time";

const { user, bootstrap, logout } = useAuth();

const initialTab = new URLSearchParams(window.location.search).get("tab");
const tab = ref(initialTab === "week" ? "week" : "today");
const events = ref([]);
const loading = ref(false);
const error = ref("");
const lastUpdated = ref(null);
const now = ref(dayjs());

let refreshTimer = null;
let clockTimer = null;
let loadSeq = 0;

const isToday = computed(() => tab.value === "today");
const todayKey = computed(() => now.value.format("YYYY-MM-DD"));

const todayEvents = computed(() =>
  events.value.filter((event) => String(event.start).slice(0, 10) === todayKey.value),
);

const weekDays = computed(() => {
  const start = now.value.startOf("week"); // 中文 locale 下周一为一周开始
  return Array.from({ length: 7 }, (_, index) => {
    const day = start.add(index, "day");
    const date = day.format("YYYY-MM-DD");
    return {
      date,
      weekday: day.format("ddd"),
      label: day.format("M月D日"),
      isToday: day.isSame(now.value, "day"),
      events: events.value.filter(
        (event) => String(event.start).slice(0, 10) === date,
      ),
    };
  }).filter((day) => day.events.length || day.isToday);
});

const totalCount = computed(() =>
  isToday.value ? todayEvents.value.length : events.value.length,
);

function rangeFor(mode) {
  if (mode === "week") {
    const start = dayjs().startOf("week");
    return {
      from: start.format("YYYY-MM-DD"),
      to: start.add(6, "day").format("YYYY-MM-DD"),
    };
  }
  const today = dayjs().format("YYYY-MM-DD");
  return { from: today, to: today };
}

function formatTime(value) {
  const date = dayjs(value);
  return date.isValid() ? date.format("HH:mm") : "--:--";
}

function syncBadge() {
  const count = events.value.filter(
    (event) => String(event.start).slice(0, 10) === dayjs().format("YYYY-MM-DD"),
  ).length;
  if (typeof navigator === "undefined") return;
  try {
    if (count > 0 && navigator.setAppBadge) {
      navigator.setAppBadge(count).catch(() => {});
    } else if (navigator.clearAppBadge) {
      navigator.clearAppBadge().catch(() => {});
    }
  } catch {
    // 部分浏览器不支持 App Badge，忽略即可
  }
}

async function load(silent = false) {
  if (!user.value) return;
  const seq = ++loadSeq;
  if (!silent) loading.value = true;
  try {
    const data = await listEvents(rangeFor(tab.value));
    if (seq !== loadSeq) return;
    events.value = (Array.isArray(data) ? data : []).sort((a, b) =>
      String(a.start).localeCompare(String(b.start)),
    );
    error.value = "";
    lastUpdated.value = dayjs();
    syncBadge();
  } catch (err) {
    if (seq !== loadSeq) return;
    if (err?.status === 401) logout();
    error.value = err?.message || "日程加载失败，请稍后重试。";
  } finally {
    if (seq === loadSeq && !silent) loading.value = false;
  }
}

function openApp(date) {
  const day = date || now.value.format("YYYY-MM-DD");
  window.location.href = `/?date=${day}&from=widget`;
}

function openEvent(event) {
  openApp(String(event.start).slice(0, 10));
}

function onVisibilityChange() {
  if (!document.hidden && user.value) load(true);
}

function onFocus() {
  if (user.value) load(true);
}

watch(tab, () => load());

onMounted(async () => {
  await bootstrap();
  if (user.value) await load();

  refreshTimer = window.setInterval(() => {
    if (!document.hidden && user.value) load(true);
  }, 60_000);
  clockTimer = window.setInterval(() => {
    now.value = dayjs();
  }, 30_000);

  document.addEventListener("visibilitychange", onVisibilityChange);
  window.addEventListener("focus", onFocus);
});

onBeforeUnmount(() => {
  window.clearInterval(refreshTimer);
  window.clearInterval(clockTimer);
  document.removeEventListener("visibilitychange", onVisibilityChange);
  window.removeEventListener("focus", onFocus);
});
</script>

<template>
  <div
    class="widget-shell relative flex min-h-[100dvh] items-start justify-center bg-[#f4f5fa] px-3 sm:items-center sm:py-8"
  >
    <!-- 背景装饰 -->
    <div
      class="pointer-events-none fixed inset-0 overflow-hidden"
      aria-hidden="true"
    >
      <div
        class="absolute -left-24 -top-24 h-[320px] w-[320px] rounded-full bg-indigo-200/45 blur-[100px]"
      />
      <div
        class="absolute -bottom-24 -right-20 h-[340px] w-[340px] rounded-full bg-violet-200/45 blur-[110px]"
      />
    </div>

    <!-- 未登录 -->
    <section
      v-if="!user"
      class="relative w-full max-w-[420px] overflow-hidden rounded-[28px] border border-white/80 bg-white/95 shadow-[0_28px_80px_-30px_rgba(79,70,229,0.35)] backdrop-blur-xl"
    >
      <header
        class="flex items-center gap-2.5 bg-gradient-to-br from-indigo-500 via-indigo-500 to-violet-500 px-5 py-4 text-white"
      >
        <div
          class="flex h-9 w-9 items-center justify-center rounded-xl bg-white/15"
        >
          <svg
            viewBox="0 0 24 24"
            class="h-5 w-5"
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
        <div>
          <p class="text-[14px] font-semibold leading-tight">拾光日程</p>
          <p class="text-[10px] text-white/70">桌面小组件</p>
        </div>
      </header>

      <div class="px-6 py-9 text-center">
        <div
          class="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-500"
        >
          <svg
            viewBox="0 0 24 24"
            class="h-6 w-6"
            fill="none"
            stroke="currentColor"
            stroke-width="1.7"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              d="M7 10V8a5 5 0 0 1 10 0v2m-11 0h12a1.5 1.5 0 0 1 1.5 1.5v7A2.5 2.5 0 0 1 17 20.5H7A2.5 2.5 0 0 1 4.5 18v-6.5A1.5 1.5 0 0 1 6 10Z"
            />
          </svg>
        </div>
        <p class="mt-4 text-[15px] font-semibold text-slate-800">
          登录后查看你的小组件
        </p>
        <p class="mt-1.5 text-[11.5px] leading-relaxed text-slate-400">
          小组件和完整日历共用同一份账号日程，登录一次就能自动刷新。
        </p>
        <button
          type="button"
          class="mt-5 inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 px-6 text-[13px] font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:brightness-105 active:scale-[0.98]"
          @click="openApp()"
        >
          打开拾光日程去登录
          <svg
            viewBox="0 0 20 20"
            class="h-4 w-4"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              d="m7.5 5 5 5-5 5"
            />
          </svg>
        </button>
      </div>

      <div class="border-t border-slate-100 px-5 py-4">
        <p class="text-[10.5px] leading-relaxed text-slate-400">
          <span class="font-semibold text-slate-500">添加到手机桌面：</span>
          安卓 Chrome 菜单 →「添加到主屏幕」，长按桌面图标可使用「今日小组件」快捷方式；iOS Safari
          分享 →「添加到主屏幕」。
        </p>
      </div>
    </section>

    <!-- 已登录：小组件 -->
    <section
      v-else
      class="relative w-full max-w-[420px] overflow-hidden rounded-[28px] border border-white/80 bg-white/95 shadow-[0_28px_80px_-30px_rgba(79,70,229,0.35)] backdrop-blur-xl"
    >
      <header
        class="bg-gradient-to-br from-indigo-500 via-indigo-500 to-violet-500 px-5 pb-4 pt-4 text-white"
      >
        <div class="flex items-center gap-2.5">
          <div
            class="flex h-9 w-9 items-center justify-center rounded-xl bg-white/15"
          >
            <svg
              viewBox="0 0 24 24"
              class="h-5 w-5"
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
          <div class="min-w-0">
            <p class="truncate text-[14px] font-semibold leading-tight">
              拾光日程
            </p>
            <p class="truncate text-[10px] text-white/70">
              {{ user.username }} · 小组件
            </p>
          </div>
          <button
            type="button"
            class="ml-auto flex h-8 w-8 items-center justify-center rounded-xl bg-white/10 text-white/85 transition hover:bg-white/20"
            aria-label="刷新日程"
            @click="load()"
          >
            <svg
              viewBox="0 0 24 24"
              class="h-4 w-4"
              :class="loading ? 'animate-spin' : ''"
              fill="none"
              stroke="currentColor"
              stroke-width="1.9"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6"
              />
            </svg>
          </button>
        </div>

        <div class="mt-4 flex items-end justify-between gap-3">
          <div>
            <p class="text-[30px] font-semibold leading-none">
              {{ now.format("D") }}
            </p>
            <p class="mt-1 text-[11px] text-white/75">
              {{ now.format("M月 · dddd") }}
            </p>
          </div>
          <div class="text-right">
            <p class="text-[10.5px] text-white/75">
              {{ isToday ? "今日安排" : "本周安排" }}
            </p>
            <p class="text-[20px] font-semibold leading-tight">
              {{ totalCount
              }}<span class="ml-1 text-[11px] font-normal text-white/70"
                >个日程</span
              >
            </p>
          </div>
        </div>

        <div class="mt-4 flex rounded-xl bg-white/15 p-1">
          <button
            type="button"
            class="h-8 flex-1 rounded-lg text-[11.5px] font-semibold transition"
            :class="
              isToday
                ? 'bg-white text-indigo-600 shadow-sm'
                : 'text-white/75 hover:text-white'
            "
            @click="tab = 'today'"
          >
            今天
          </button>
          <button
            type="button"
            class="h-8 flex-1 rounded-lg text-[11.5px] font-semibold transition"
            :class="
              !isToday
                ? 'bg-white text-indigo-600 shadow-sm'
                : 'text-white/75 hover:text-white'
            "
            @click="tab = 'week'"
          >
            本周
          </button>
        </div>
      </header>

      <div class="px-4 py-4">
        <p
          v-if="error"
          class="mb-3 rounded-lg bg-rose-50 px-3 py-2 text-[11px] font-medium text-rose-600"
        >
          {{ error }}
        </p>

        <!-- 今天 -->
        <template v-if="isToday">
          <div v-if="loading && !events.length" class="space-y-2 py-2">
            <div
              v-for="index in 3"
              :key="index"
              class="h-[54px] animate-pulse rounded-xl bg-slate-100/80"
            />
          </div>

          <div v-else-if="todayEvents.length" class="space-y-1.5">
            <button
              v-for="event in todayEvents"
              :key="event.id"
              type="button"
              class="flex w-full items-stretch gap-2.5 rounded-xl border border-slate-100 bg-white px-2.5 py-2 text-left shadow-sm transition hover:border-indigo-200 hover:bg-indigo-50/40"
              @click="openEvent(event)"
            >
              <span
                class="flex w-[46px] shrink-0 flex-col items-center justify-center rounded-lg py-1"
                :style="{ backgroundColor: getPriorityStyle(event.priority).bg }"
              >
                <span
                  class="text-[11px] font-bold"
                  :style="{ color: getPriorityStyle(event.priority).text }"
                  >{{ formatTime(event.start) }}</span
                >
                <span
                  class="text-[9px]"
                  :style="{ color: getPriorityStyle(event.priority).text }"
                  >{{ formatTime(event.end) }}</span
                >
              </span>
              <span class="min-w-0 flex-1 self-center">
                <span
                  class="block truncate text-[12.5px] font-semibold text-slate-800"
                  >{{ event.title }}</span
                >
                <span
                  v-if="event.remark"
                  class="mt-0.5 block truncate text-[10.5px] text-slate-400"
                  >{{ event.remark }}</span
                >
              </span>
              <span
                class="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full"
                :style="{
                  backgroundColor: getPriorityStyle(event.priority).accent,
                }"
              />
            </button>
          </div>

          <div v-else class="py-9 text-center">
            <div
              class="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-400"
            >
              <svg
                viewBox="0 0 24 24"
                class="h-5 w-5"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z"
                />
              </svg>
            </div>
            <p class="mt-3 text-[12.5px] font-semibold text-slate-600">
              今天没有安排
            </p>
            <p class="mt-1 text-[10.5px] text-slate-400">
              好好休息，或者去安排一件想做的事 ☕️
            </p>
          </div>
        </template>

        <!-- 本周 -->
        <template v-else>
          <div v-if="loading && !events.length" class="space-y-2 py-2">
            <div
              v-for="index in 4"
              :key="index"
              class="h-[54px] animate-pulse rounded-xl bg-slate-100/80"
            />
          </div>

          <div v-else-if="events.length" class="space-y-3">
            <div v-for="day in weekDays" :key="day.date">
              <div class="mb-1.5 flex items-center gap-2 px-0.5">
                <span
                  class="text-[11px] font-semibold"
                  :class="day.isToday ? 'text-indigo-600' : 'text-slate-500'"
                  >{{ day.weekday }}</span
                >
                <span class="text-[10px] text-slate-400">{{ day.label }}</span>
                <span
                  v-if="day.isToday"
                  class="rounded-full bg-indigo-50 px-1.5 py-0.5 text-[9px] font-semibold text-indigo-500"
                  >今天</span
                >
                <span class="ml-auto text-[9.5px] text-slate-300"
                  >{{ day.events.length }} 个</span
                >
              </div>
              <div class="space-y-1.5">
                <button
                  v-for="event in day.events"
                  :key="event.id"
                  type="button"
                  class="flex w-full items-stretch gap-2.5 rounded-xl border border-slate-100 bg-white px-2.5 py-2 text-left shadow-sm transition hover:border-indigo-200 hover:bg-indigo-50/40"
                  @click="openEvent(event)"
                >
                  <span
                    class="flex w-[46px] shrink-0 flex-col items-center justify-center rounded-lg py-1"
                    :style="{
                      backgroundColor: getPriorityStyle(event.priority).bg,
                    }"
                  >
                    <span
                      class="text-[11px] font-bold"
                      :style="{ color: getPriorityStyle(event.priority).text }"
                      >{{ formatTime(event.start) }}</span
                    >
                    <span
                      class="text-[9px]"
                      :style="{ color: getPriorityStyle(event.priority).text }"
                      >{{ formatTime(event.end) }}</span
                    >
                  </span>
                  <span class="min-w-0 flex-1 self-center">
                    <span
                      class="block truncate text-[12.5px] font-semibold text-slate-800"
                      >{{ event.title }}</span
                    >
                    <span
                      v-if="event.remark"
                      class="mt-0.5 block truncate text-[10.5px] text-slate-400"
                      >{{ event.remark }}</span
                    >
                  </span>
                  <span
                    class="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full"
                    :style="{
                      backgroundColor: getPriorityStyle(event.priority).accent,
                    }"
                  />
                </button>
              </div>
            </div>
          </div>

          <div v-else class="py-9 text-center">
            <div
              class="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-400"
            >
              <svg
                viewBox="0 0 24 24"
                class="h-5 w-5"
                fill="none"
                stroke="currentColor"
                stroke-width="1.7"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M4.5 7.5h15M7 3.5v4m10-4v4M5.5 5.5h13A1.5 1.5 0 0 1 20 7v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19V7a1.5 1.5 0 0 1 1.5-1.5Z"
                />
              </svg>
            </div>
            <p class="mt-3 text-[12.5px] font-semibold text-slate-600">
              本周还没有安排
            </p>
            <p class="mt-1 text-[10.5px] text-slate-400">
              打开完整日历，用一句话安排一下
            </p>
          </div>
        </template>

        <div class="mt-4 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
          <span class="text-[9.5px] text-slate-300">
            {{ lastUpdated ? `更新于 ${lastUpdated.format("HH:mm")}` : "" }}
            · 每分钟自动刷新
          </span>
          <button
            type="button"
            class="flex items-center gap-1 text-[11px] font-semibold text-indigo-500 transition hover:text-indigo-600"
            @click="openApp()"
          >
            打开完整日历
            <svg
              viewBox="0 0 20 20"
              class="h-3.5 w-3.5"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="m7.5 5 5 5-5 5"
              />
            </svg>
          </button>
        </div>
      </div>

      <details class="border-t border-slate-100 px-5 py-3">
        <summary
          class="cursor-pointer select-none text-[10.5px] font-semibold text-slate-400 transition hover:text-indigo-500"
        >
          怎么放到手机桌面？
        </summary>
        <div class="mt-2 space-y-1 text-[10.5px] leading-relaxed text-slate-400">
          <p>
            <span class="font-semibold text-slate-500">安卓：</span>
            Chrome 菜单 →「添加到主屏幕 / 安装应用」，之后长按桌面上的拾光日程图标，选择「今日小组件」快捷方式。
          </p>
          <p>
            <span class="font-semibold text-slate-500">iOS：</span>
            Safari 分享按钮 →「添加到主屏幕」。小组件页会和完整日历使用同一个登录状态。
          </p>
        </div>
      </details>
    </section>
  </div>
</template>
