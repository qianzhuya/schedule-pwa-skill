<script setup>
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from "vue";
import dayjs from "dayjs";
import { PRIORITY_OPTIONS, getPriorityStyle } from "../utils/priority";
import { fromInputValue, toInputValue } from "../utils/time";

const props = defineProps({
  open: { type: Boolean, default: false },
  event: { type: Object, default: null },
});

const emit = defineEmits(["close", "save", "delete"]);

const form = ref({ title: "", start: "", end: "", priority: "中", remark: "" });
const error = ref("");
const confirmDelete = ref(false);
const titleRef = ref(null);

const isEdit = computed(() => Boolean(props.event?.id));

function hydrate() {
  const baseStart = props.event?.start
    ? dayjs(props.event.start)
    : dayjs().add(1, "hour").startOf("hour");
  const baseEnd = props.event?.end
    ? dayjs(props.event.end)
    : baseStart.add(1, "hour");
  form.value = {
    title: props.event?.title || "",
    start: toInputValue(baseStart),
    end: toInputValue(baseEnd),
    priority: props.event?.priority || "中",
    remark: props.event?.remark || "",
  };
  error.value = "";
  confirmDelete.value = false;
}

watch(
  () => props.open,
  async (open) => {
    if (!open) {
      // 保存 / 删除后父组件会直接关闭弹窗，这里也要解除滚动锁
      document.body.style.overflow = "";
      return;
    }
    hydrate();
    document.body.style.overflow = "hidden";
    await nextTick();
    titleRef.value?.focus();
  },
);

watch(
  () => props.event,
  () => {
    if (props.open) hydrate();
  },
);

function close() {
  document.body.style.overflow = "";
  emit("close");
}

function submit() {
  const title = form.value.title.trim();
  if (!title) {
    error.value = "给这个日程起个名字吧";
    titleRef.value?.focus();
    return;
  }
  if (!form.value.start || !form.value.end) {
    error.value = "请填写开始和结束时间";
    return;
  }
  if (!dayjs(form.value.end).isAfter(dayjs(form.value.start))) {
    error.value = "结束时间必须晚于开始时间";
    return;
  }

  error.value = "";
  emit("save", {
    title,
    start: fromInputValue(form.value.start),
    end: fromInputValue(form.value.end),
    priority: form.value.priority,
    remark: form.value.remark.trim(),
  });
}

function onKeydown(event) {
  if (event.key === "Escape" && props.open) close();
}

onMounted(() => window.addEventListener("keydown", onKeydown));
onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKeydown);
  document.body.style.overflow = "";
});
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div
        v-if="open"
        class="fixed inset-0 z-[70] flex items-end justify-center bg-slate-950/35 p-0 backdrop-blur-sm sm:items-center sm:p-5"
        @click.self="close"
      >
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="event-dialog-title"
          class="w-full max-w-lg rounded-t-[28px] border border-white/70 bg-white p-5 shadow-2xl shadow-slate-950/20 sm:rounded-[28px] sm:p-6"
        >
          <div class="flex items-start gap-3">
            <div
              class="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-500"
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
                  d="M8 3v3m8-3v3M4.5 9h15M6 5.5h12A2.5 2.5 0 0 1 20.5 8v9A2.5 2.5 0 0 1 18 19.5H6A2.5 2.5 0 0 1 3.5 17V8A2.5 2.5 0 0 1 6 5.5Z"
                />
              </svg>
            </div>
            <div class="min-w-0 flex-1">
              <h3
                id="event-dialog-title"
                class="text-[17px] font-semibold tracking-tight text-slate-900"
              >
                {{ isEdit ? "编辑日程" : "新建日程" }}
              </h3>
              <p class="mt-0.5 text-[11px] text-slate-400">
                {{
                  isEdit
                    ? "调整时间、标题或优先级后保存"
                    : "手动补充一个日程，或直接交给 AI 安排"
                }}
              </p>
            </div>
            <button
              type="button"
              class="-mr-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
              aria-label="关闭"
              @click="close"
            >
              <svg
                viewBox="0 0 24 24"
                class="h-5 w-5"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <path stroke-linecap="round" d="m6 6 12 12M18 6 6 18" />
              </svg>
            </button>
          </div>

          <form class="mt-5 space-y-4" @submit.prevent="submit">
            <label class="block">
              <span
                class="mb-1.5 block text-[11.5px] font-semibold text-slate-600"
                >日程标题</span
              >
              <input
                ref="titleRef"
                v-model="form.title"
                type="text"
                maxlength="60"
                placeholder="例如：学习英语"
                class="h-11 w-full rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 text-[13px] text-slate-800 outline-none transition placeholder:text-slate-300 focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100/70"
              />
            </label>

            <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label class="block">
                <span
                  class="mb-1.5 block text-[11.5px] font-semibold text-slate-600"
                  >开始时间</span
                >
                <input
                  v-model="form.start"
                  type="datetime-local"
                  class="h-11 w-full rounded-xl border border-slate-200 bg-slate-50/60 px-3 text-[12.5px] text-slate-700 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100/70"
                />
              </label>
              <label class="block">
                <span
                  class="mb-1.5 block text-[11.5px] font-semibold text-slate-600"
                  >结束时间</span
                >
                <input
                  v-model="form.end"
                  type="datetime-local"
                  class="h-11 w-full rounded-xl border border-slate-200 bg-slate-50/60 px-3 text-[12.5px] text-slate-700 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100/70"
                />
              </label>
            </div>

            <div>
              <span
                class="mb-1.5 block text-[11.5px] font-semibold text-slate-600"
                >优先级</span
              >
              <div class="grid grid-cols-3 gap-2">
                <button
                  v-for="priority in PRIORITY_OPTIONS"
                  :key="priority"
                  type="button"
                  class="flex h-10 items-center justify-center gap-1.5 rounded-xl border text-[12px] font-semibold transition"
                  :class="
                    form.priority === priority
                      ? getPriorityStyle(priority).solid
                      : 'border-slate-200 bg-white text-slate-500 hover:border-slate-300'
                  "
                  @click="form.priority = priority"
                >
                  <span
                    class="h-1.5 w-1.5 rounded-full"
                    :style="{
                      backgroundColor: getPriorityStyle(priority).accent,
                    }"
                  />
                  {{ priority }}
                </button>
              </div>
            </div>

            <label class="block">
              <span
                class="mb-1.5 block text-[11.5px] font-semibold text-slate-600"
                >备注
                <span class="font-normal text-slate-300">（选填）</span></span
              >
              <textarea
                v-model="form.remark"
                rows="2"
                maxlength="300"
                placeholder="补充地点、准备事项等"
                class="w-full resize-none rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 py-2.5 text-[12.5px] leading-relaxed text-slate-700 outline-none transition placeholder:text-slate-300 focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100/70"
              />
            </label>

            <p
              v-if="error"
              class="rounded-lg bg-rose-50 px-3 py-2 text-[11.5px] font-medium text-rose-600"
            >
              {{ error }}
            </p>

            <div class="flex items-center justify-between gap-2 pt-1">
              <button
                v-if="isEdit"
                type="button"
                class="h-10 rounded-xl px-3 text-[11.5px] font-semibold text-rose-500 transition hover:bg-rose-50"
                @click="confirmDelete ? emit('delete') : (confirmDelete = true)"
              >
                {{ confirmDelete ? "确认删除？" : "删除日程" }}
              </button>
              <span v-else />

              <div class="flex items-center gap-2">
                <button
                  type="button"
                  class="h-10 rounded-xl px-4 text-[12px] font-semibold text-slate-500 transition hover:bg-slate-100"
                  @click="close"
                >
                  取消
                </button>
                <button
                  type="submit"
                  class="h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 px-5 text-[12px] font-semibold text-white shadow-md shadow-indigo-500/20 transition hover:brightness-105 active:scale-[0.98]"
                >
                  {{ isEdit ? "保存修改" : "创建日程" }}
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
