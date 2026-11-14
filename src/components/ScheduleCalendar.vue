<script setup>
import { computed, ref } from "vue";
import FullCalendar from "@fullcalendar/vue3";
import dayGridPlugin from "@fullcalendar/daygrid";
import timeGridPlugin from "@fullcalendar/timegrid";
import interactionPlugin from "@fullcalendar/interaction";
import zhCn from "@fullcalendar/core/locales/zh-cn";
import dayjs from "dayjs";
import { getPriorityStyle } from "../utils/priority";
import { toLocalISO } from "../utils/time";

const props = defineProps({
  events: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
});

const emit = defineEmits(["select-event", "move-event", "new-event"]);

const calendarRef = ref(null);
const title = ref("");
const activeView = ref("dayGridMonth");

const viewOptions = [
  { value: "dayGridMonth", label: "月" },
  { value: "timeGridWeek", label: "周" },
  { value: "timeGridDay", label: "日" },
];

const calendarApi = () => calendarRef.value?.getApi();

function changeView(view) {
  activeView.value = view;
  calendarApi()?.changeView(view);
}

function go(direction) {
  const api = calendarApi();
  if (!api) return;
  if (direction === "prev") api.prev();
  else api.next();
}

function goToday() {
  calendarApi()?.today();
}

function focusDate(value) {
  const api = calendarApi();
  const date = dayjs(value);
  if (!api || !value || !date.isValid()) return;
  api.gotoDate(date.toDate());
}

// 供父组件在 AI 添加日程后自动跳转到对应日期
defineExpose({ focusDate });

function onEventClick(info) {
  emit("select-event", info.event.id);
}

function onEventChange(info) {
  if (!info.event.start) return;
  emit("move-event", {
    id: info.event.id,
    start: toLocalISO(info.event.start),
    end: toLocalISO(
      info.event.end || dayjs(info.event.start).add(1, "hour").toDate(),
    ),
    allDay: info.event.allDay,
  });
}

const calendarOptions = computed(() => ({
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  initialView: "dayGridMonth",
  locale: zhCn,
  firstDay: 1,
  headerToolbar: false,
  height: "100%",
  expandRows: true,
  fixedWeekCount: false,
  showNonCurrentDates: false,
  dayMaxEvents: 3,
  moreLinkText: (count) => `+${count}`,
  editable: true,
  eventStartEditable: true,
  eventDurationEditable: true,
  allDaySlot: false,
  slotMinTime: "07:00:00",
  slotMaxTime: "23:00:00",
  scrollTime: "08:00:00",
  nowIndicator: true,
  eventTimeFormat: { hour: "2-digit", minute: "2-digit", hour12: false },
  // 中文 locale 默认会渲染成「13日」，这里只保留日期数字
  dayCellContent: (arg) => String(arg.date.getDate()),
  events: props.events,
  datesSet: (info) => {
    title.value = info.view.title;
    activeView.value = info.view.type;
  },
  eventClick: onEventClick,
  eventDrop: onEventChange,
  eventResize: onEventChange,
  dateClick: (info) => emit("new-event", info.date),
  eventDidMount: (info) => {
    const remark = info.event.extendedProps?.remark;
    info.el.title = remark
      ? `${info.event.title}\n${remark}`
      : info.event.title;
  },
}));
</script>

<template>
  <section
    class="relative flex h-full min-h-0 flex-col overflow-hidden rounded-[26px] border border-white/80 bg-white/90 shadow-[0_24px_70px_-28px_rgba(79,70,229,0.28)] backdrop-blur-xl"
  >
    <!-- 工具栏 -->
    <header
      class="flex flex-wrap items-center justify-between gap-x-3 gap-y-3 border-b border-slate-100/90 px-4 py-4 sm:px-6"
    >
      <div class="min-w-0 flex-1">
        <p
          class="text-[10px] font-bold uppercase tracking-[0.2em] text-indigo-400"
        >
          Schedule Overview
        </p>
        <div class="mt-1 flex min-w-0 items-baseline gap-2.5">
          <h2
            class="truncate text-[22px] font-semibold tracking-tight text-slate-900 sm:text-[26px]"
          >
            {{ title || "我的日程" }}
          </h2>
          <span
            class="hidden shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[10.5px] font-medium text-slate-500 sm:inline"
          >
            {{ events.length }} 个日程
          </span>
          <span
            v-if="loading"
            class="flex shrink-0 items-center gap-1.5 rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-medium text-indigo-500"
          >
            <span
              class="h-2.5 w-2.5 animate-spin rounded-full border border-indigo-200 border-t-indigo-500"
            />
            同步中
          </span>
        </div>
        <p class="mt-1 hidden text-[11px] text-slate-400 sm:block">
          点击日程编辑，拖拽即可调整时间
        </p>
      </div>

      <div
        class="flex w-full items-center justify-between gap-2 sm:w-auto sm:justify-end"
      >
        <!-- 上一页 / 今天 / 下一页 -->
        <div
          class="flex items-center rounded-xl border border-slate-200 bg-white p-0.5 shadow-sm"
        >
          <button
            type="button"
            class="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-50 hover:text-slate-700"
            aria-label="上一页"
            @click="go('prev')"
          >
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
                d="m12.5 5-5 5 5 5"
              />
            </svg>
          </button>
          <button
            type="button"
            class="h-8 rounded-lg px-2.5 text-[11.5px] font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-slate-900"
            @click="goToday"
          >
            今天
          </button>
          <button
            type="button"
            class="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-50 hover:text-slate-700"
            aria-label="下一页"
            @click="go('next')"
          >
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

        <!-- 视图切换 -->
        <div class="flex rounded-xl bg-slate-100/90 p-0.5">
          <button
            v-for="view in viewOptions"
            :key="view.value"
            type="button"
            class="h-8 w-9 rounded-lg text-[11.5px] font-semibold transition"
            :class="
              activeView === view.value
                ? 'bg-white text-indigo-600 shadow-sm'
                : 'text-slate-400 hover:text-slate-600'
            "
            @click="changeView(view.value)"
          >
            {{ view.label }}
          </button>
        </div>

        <button
          type="button"
          class="flex h-9 items-center gap-1.5 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 px-3 text-[11.5px] font-semibold text-white shadow-md shadow-indigo-500/20 transition hover:brightness-105 active:scale-[0.98]"
          @click="emit('new-event')"
        >
          <svg
            viewBox="0 0 20 20"
            class="h-4 w-4"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          >
            <path stroke-linecap="round" d="M10 4.5v11M4.5 10h11" />
          </svg>
          <span class="hidden sm:inline">新建</span>
        </button>
      </div>
    </header>

    <!-- 日历主体 -->
    <div class="relative min-h-0 flex-1 px-1 pb-1 pt-1 sm:px-3 sm:pb-2 sm:pt-2">
      <FullCalendar ref="calendarRef" :options="calendarOptions" class="h-full">
        <template #eventContent="arg">
          <div
            class="flex h-full w-full items-center gap-1.5 overflow-hidden px-1.5"
          >
            <span
              class="h-1.5 w-1.5 shrink-0 rounded-full"
              :style="{
                backgroundColor:
                  arg.event.extendedProps?.accent ||
                  getPriorityStyle(arg.event.extendedProps?.priority).accent,
              }"
            />
            <span
              v-if="arg.timeText"
              class="shrink-0 text-[10px] font-semibold opacity-70"
              >{{ arg.timeText }}</span
            >
            <span class="truncate text-[11px] font-semibold">{{
              arg.event.title
            }}</span>
          </div>
        </template>
      </FullCalendar>

      <!-- 空状态引导 -->
      <div
        v-if="events.length === 0 && !loading"
        class="pointer-events-none absolute inset-0 z-10 flex items-center justify-center px-6"
      >
        <div
          class="max-w-[310px] rounded-2xl border border-slate-100 bg-white/95 px-5 py-5 text-center shadow-xl shadow-slate-200/60 backdrop-blur"
        >
          <div
            class="mx-auto flex h-11 w-11 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-500"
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
          <p class="mt-3 text-[13px] font-semibold text-balance text-slate-800">
            日历还是空的
          </p>
          <p
            class="mt-1 text-[11px] leading-relaxed text-pretty text-slate-400"
          >
            <span class="hidden lg:inline"
              >在左侧告诉 AI 你的安排，日程会自动出现在这里。</span
            >
            <span class="lg:hidden"
              >点右下角的 AI 助手，用一句话安排你的日程。</span
            >
          </p>
        </div>
      </div>
    </div>
  </section>
</template>
