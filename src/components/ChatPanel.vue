<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { importScheduleFromImage, parseSchedule } from "../api/schedule";
import { compressImage } from "../utils/image";
import { formatEventTime } from "../utils/time";
import { getPriorityStyle } from "../utils/priority";

const props = defineProps({
  user: { type: Object, default: null },
});

const emit = defineEmits([
  "events-created",
  "close",
  "logout",
  "export-backup",
  "import-backup",
]);

const suggestions = [
  { icon: "🌙", text: "下周一至周五每晚 7 点学英语 1 小时" },
  { icon: "☕️", text: "明天下午 3 点和产品组开会，讨论下个版本" },
  { icon: "🏃", text: "本周六上午 9 点去爬山，提醒我带水" },
];

const messages = ref([
  {
    id: "welcome",
    role: "assistant",
    text: "你好，我是你的 AI 日程助手 ✨",
    hint: "用一句话告诉我你的安排，或者上传一张课表照片，我会自动整理并放进日历。",
    events: [],
  },
]);

const input = ref("");
const loading = ref(false);
const uploading = ref(false);
const listRef = ref(null);
const textareaRef = ref(null);
const fileInputRef = ref(null);
const backupInputRef = ref(null);
const userMenuOpen = ref(false);
const userMenuRef = ref(null);

const showSuggestions = computed(() => messages.value.length <= 1);
const busy = computed(() => loading.value || uploading.value);
const userInitial = computed(() =>
  String(props.user?.username || "?").slice(0, 1).toUpperCase(),
);

let messageSeed = 0;
function nextId() {
  messageSeed += 1;
  return `message-${Date.now()}-${messageSeed}`;
}

function scrollToBottom() {
  nextTick(() => {
    const el = listRef.value;
    if (el) el.scrollTop = el.scrollHeight;
  });
}

function resizeTextarea() {
  const el = textareaRef.value;
  if (!el) return;
  el.style.height = "auto";
  el.style.height = `${Math.min(el.scrollHeight, 116)}px`;
}

async function send(text) {
  const content = String(text ?? input.value).trim();
  if (!content || busy.value) return;

  messages.value.push({ id: nextId(), role: "user", text: content });
  input.value = "";
  nextTick(resizeTextarea);
  loading.value = true;
  scrollToBottom();

  try {
    const timezone =
      Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Shanghai";
    const data = await parseSchedule(content, timezone);
    const events = Array.isArray(data?.events) ? data.events : [];

    if (events.length) emit("events-created", events);

    messages.value.push({
      id: nextId(),
      role: "assistant",
      text:
        events.length > 0
          ? data.summary ||
            `已为你安排 ${events.length} 个日程，已同步到右侧日历。`
          : "我暂时没有识别出明确的日程。可以补充一下日期、时间或具体事项吗？",
      events,
    });
  } catch (error) {
    messages.value.push({
      id: nextId(),
      role: "assistant",
      text: error?.message || "解析失败了，请稍后再试一次。",
      error: true,
    });
  } finally {
    loading.value = false;
    scrollToBottom();
  }
}

function onEnter(event) {
  if (event.isComposing || event.shiftKey) return;
  event.preventDefault();
  send();
}

function useSuggestion(suggestion) {
  send(suggestion.text);
}

/* ---------- 课表图片导入 ---------- */
function pickImage() {
  if (busy.value) return;
  fileInputRef.value?.click();
}

async function onFileChange(event) {
  const inputEl = event.target;
  const file = inputEl.files?.[0];
  inputEl.value = "";
  if (!file || busy.value) return;

  if (!file.type.startsWith("image/")) {
    messages.value.push({
      id: nextId(),
      role: "assistant",
      text: "请选择图片文件（JPG / PNG / WEBP / BMP）。",
      error: true,
    });
    scrollToBottom();
    return;
  }

  messages.value.push({
    id: nextId(),
    role: "user",
    text: `📷 上传课表图片：${file.name || "课表"}`,
  });
  uploading.value = true;
  scrollToBottom();

  try {
    const timezone =
      Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Shanghai";
    const compressed = await compressImage(file);
    const data = await importScheduleFromImage(compressed, timezone);
    const events = Array.isArray(data?.events) ? data.events : [];

    if (events.length) emit("events-created", events);

    messages.value.push({
      id: nextId(),
      role: "assistant",
      text:
        data?.summary ||
        (events.length
          ? `已从图片中整理出 ${events.length} 个日程。`
          : "图片识别完了，但没有提取到可用的课程安排。可以换一张更清晰的课表照片再试。"),
      events,
      ocrPreview: data?.ocr_text || "",
      ocrLineCount: data?.ocr_line_count || 0,
    });
  } catch (error) {
    messages.value.push({
      id: nextId(),
      role: "assistant",
      text: error?.message || "课表识别失败，请稍后再试。",
      error: true,
    });
  } finally {
    uploading.value = false;
    scrollToBottom();
  }
}

/* ---------- 账号菜单 ---------- */
function onDocumentClick(event) {
  if (
    userMenuOpen.value &&
    userMenuRef.value &&
    !userMenuRef.value.contains(event.target)
  ) {
    userMenuOpen.value = false;
  }
}

function handleLogout() {
  userMenuOpen.value = false;
  emit("logout");
}

function handleExportBackup() {
  userMenuOpen.value = false;
  emit("export-backup");
}

function pickBackupFile() {
  userMenuOpen.value = false;
  backupInputRef.value?.click();
}

function onBackupFileChange(event) {
  const inputEl = event.target;
  const file = inputEl.files?.[0];
  inputEl.value = "";
  if (file) emit("import-backup", file);
}

onMounted(() => document.addEventListener("click", onDocumentClick));
onBeforeUnmount(() => document.removeEventListener("click", onDocumentClick));
</script>

<template>
  <div class="flex h-full min-h-0 flex-col bg-white/90">
    <!-- 品牌与标题 -->
    <header
      class="flex items-center gap-3 border-b border-slate-100/90 px-4 pb-4 pt-safe sm:px-5"
    >
      <div
        class="relative flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 via-indigo-500 to-violet-500 shadow-lg shadow-indigo-500/25"
      >
        <svg
          viewBox="0 0 24 24"
          class="h-6 w-6 text-white"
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
        <span
          class="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-white shadow"
        >
          <svg
            viewBox="0 0 12 12"
            class="h-3 w-3 text-amber-400"
            fill="currentColor"
          >
            <path
              d="M6 0l1.4 4.6L12 6l-4.6 1.4L6 12 4.6 7.4 0 6l4.6-1.4L6 0Z"
            />
          </svg>
        </span>
      </div>

      <div class="min-w-0 flex-1">
        <div class="flex items-center gap-2">
          <h1
            class="truncate text-[17px] font-semibold tracking-tight text-slate-900"
          >
            拾光日程
          </h1>
          <span
            class="rounded-full bg-indigo-50 px-1.5 py-0.5 text-[10px] font-semibold text-indigo-500"
            >AI</span
          >
        </div>
        <p class="truncate text-[11px] text-slate-400">
          自然语言，一句话排好日程
        </p>
      </div>

      <!-- 账号菜单 -->
      <div ref="userMenuRef" class="relative shrink-0">
        <button
          type="button"
          class="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-[12px] font-bold text-indigo-600 shadow-sm shadow-indigo-100 transition hover:bg-indigo-100"
          :aria-label="`账号菜单：${props.user?.username || '未登录'}`"
          @click="userMenuOpen = !userMenuOpen"
        >
          {{ userInitial }}
        </button>

        <Transition name="fade">
          <div
            v-if="userMenuOpen"
            class="absolute right-0 top-11 z-30 w-44 overflow-hidden rounded-xl border border-slate-100 bg-white p-1.5 shadow-xl shadow-slate-900/10"
          >
            <p
              class="px-2.5 pb-1 pt-1 text-[9.5px] font-semibold uppercase tracking-[0.14em] text-slate-400"
            >
              当前账号
            </p>
            <p
              class="truncate px-2.5 pb-1.5 text-[12.5px] font-semibold text-slate-700"
            >
              {{ props.user?.username }}
            </p>
            <a
              href="/widget.html"
              class="block rounded-lg px-2.5 py-2 text-[12px] font-medium text-slate-600 transition hover:bg-slate-50"
              @click="userMenuOpen = false"
            >
              打开桌面小组件
            </a>
            <button
              type="button"
              class="w-full rounded-lg px-2.5 py-2 text-left text-[12px] font-medium text-slate-600 transition hover:bg-slate-50"
              @click="handleExportBackup"
            >
              导出数据备份
            </button>
            <button
              type="button"
              class="w-full rounded-lg px-2.5 py-2 text-left text-[12px] font-medium text-slate-600 transition hover:bg-slate-50"
              @click="pickBackupFile"
            >
              导入数据备份
            </button>
            <p class="px-2.5 pb-1 pt-1 text-[9px] leading-snug text-slate-400">
              PWA 与 App 的本地存储互相隔离，可用备份文件迁移
            </p>
            <button
              type="button"
              class="w-full rounded-lg px-2.5 py-2 text-left text-[12px] font-semibold text-rose-500 transition hover:bg-rose-50"
              @click="handleLogout"
            >
              退出登录
            </button>
          </div>
        </Transition>

        <!-- 放在菜单 v-if 之外：选择文件期间菜单可以关闭 -->
        <input
          ref="backupInputRef"
          type="file"
          accept="application/json,.json"
          class="hidden"
          @change="onBackupFileChange"
        />
      </div>

      <button
        type="button"
        class="-mr-1 flex h-9 w-9 items-center justify-center rounded-xl text-slate-400 transition hover:bg-slate-100 hover:text-slate-700 lg:hidden"
        aria-label="关闭对话面板"
        @click="emit('close')"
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
    </header>

    <!-- 对话消息 -->
    <div
      ref="listRef"
      class="min-h-0 flex-1 overflow-y-auto overflow-x-hidden px-4 py-5 sm:px-5"
    >
      <div
        class="flex min-h-full flex-col"
        :class="showSuggestions ? 'justify-center' : ''"
      >
        <div class="space-y-5">
          <div
            v-for="message in messages"
            :key="message.id"
            class="animate-fade-up"
            :class="
              message.role === 'user'
                ? 'flex justify-end pl-8'
                : 'flex items-start gap-2.5 pr-3'
            "
          >
            <div
              v-if="message.role === 'assistant'"
              class="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-sm shadow-indigo-500/20"
            >
              <svg
                viewBox="0 0 24 24"
                class="h-4 w-4"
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
            </div>

            <div
              class="min-w-0"
              :class="
                message.role === 'user'
                  ? 'max-w-[88%]'
                  : 'max-w-[calc(100%-38px)]'
              "
            >
              <div
                v-if="message.role === 'assistant'"
                class="rounded-2xl rounded-tl-md border border-slate-100 bg-slate-50/90 px-3.5 py-2.5 text-[13px] leading-relaxed"
                :class="
                  message.error
                    ? 'border-rose-100 bg-rose-50/80 text-rose-600'
                    : 'text-slate-700'
                "
              >
                <p class="whitespace-pre-wrap break-words">
                  {{ message.text }}
                </p>
                <p
                  v-if="message.hint"
                  class="mt-1 text-[12px] leading-relaxed text-slate-400"
                >
                  {{ message.hint }}
                </p>
              </div>

              <div
                v-else
                class="rounded-2xl rounded-br-md bg-gradient-to-br from-indigo-500 to-violet-500 px-3.5 py-2.5 text-[13px] leading-relaxed text-white shadow-md shadow-indigo-500/15"
              >
                <p class="whitespace-pre-wrap break-words">
                  {{ message.text }}
                </p>
              </div>

              <!-- AI 解析出的日程卡片 -->
              <div v-if="message.events?.length" class="mt-2 space-y-1.5">
                <div
                  v-for="(event, index) in message.events"
                  :key="`${message.id}-${index}`"
                  class="rounded-xl border bg-white px-3 py-2 shadow-sm"
                  :style="{
                    borderColor: getPriorityStyle(event.priority).border,
                  }"
                >
                  <div class="flex items-center gap-1.5">
                    <span
                      class="h-1.5 w-1.5 shrink-0 rounded-full"
                      :style="{
                        backgroundColor: getPriorityStyle(event.priority)
                          .accent,
                      }"
                    />
                    <span
                      class="truncate text-[10.5px] font-medium text-slate-400"
                    >
                      {{ formatEventTime(event.start, event.end) }}
                    </span>
                    <span
                      class="ml-auto shrink-0 rounded-full px-1.5 py-[1px] text-[9.5px] font-semibold"
                      :style="{
                        backgroundColor: getPriorityStyle(event.priority).bg,
                        color: getPriorityStyle(event.priority).text,
                      }"
                    >
                      {{ getPriorityStyle(event.priority).label }}
                    </span>
                  </div>
                  <p
                    class="mt-0.5 truncate text-[12.5px] font-semibold text-slate-800"
                  >
                    {{ event.title }}
                  </p>
                  <p
                    v-if="event.remark"
                    class="mt-0.5 line-clamp-2 text-[11px] leading-snug text-slate-400"
                  >
                    {{ event.remark }}
                  </p>
                </div>
              </div>

              <!-- 课表 OCR 原文，方便核对识别结果 -->
              <details
                v-if="message.ocrPreview"
                class="mt-2 rounded-xl border border-slate-100 bg-white px-3 py-2 shadow-sm"
              >
                <summary
                  class="cursor-pointer select-none text-[10.5px] font-semibold text-slate-400 transition hover:text-indigo-500"
                >
                  查看识别到的课表文字（{{ message.ocrLineCount }} 行）
                </summary>
                <pre
                  class="mt-2 max-h-48 overflow-auto whitespace-pre-wrap break-words text-[10.5px] leading-relaxed text-slate-500"
                  >{{ message.ocrPreview }}</pre
                >
              </details>
            </div>
          </div>

          <!-- 解析中 -->
          <div v-if="busy" class="flex items-start gap-2.5 pr-3">
            <div
              class="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-500 text-white"
            >
              <svg
                viewBox="0 0 24 24"
                class="h-4 w-4"
                fill="none"
                stroke="currentColor"
                stroke-width="1.9"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z"
                />
              </svg>
            </div>
            <div
              class="flex items-center gap-2 rounded-2xl rounded-tl-md border border-slate-100 bg-slate-50/90 px-3.5 py-3"
            >
              <span class="typing-dot h-1.5 w-1.5 rounded-full bg-indigo-400" />
              <span class="typing-dot h-1.5 w-1.5 rounded-full bg-indigo-400" />
              <span class="typing-dot h-1.5 w-1.5 rounded-full bg-indigo-400" />
              <span class="ml-1 text-[11px] text-slate-400">{{
                uploading ? "正在识别课表图片…" : "正在理解你的安排…"
              }}</span>
            </div>
          </div>
        </div>

        <!-- 欢迎页的建议 -->
        <div v-if="showSuggestions" class="mt-7">
          <p
            class="mb-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400"
          >
            试试这样说
          </p>
          <div class="space-y-1.5">
            <button
              v-for="suggestion in suggestions"
              :key="suggestion.text"
              type="button"
              class="group flex w-full items-center gap-2 rounded-xl border border-slate-100 bg-white px-3 py-2.5 text-left text-[11.5px] text-slate-500 shadow-sm transition hover:border-indigo-200 hover:bg-indigo-50/60 hover:text-indigo-700"
              @click="useSuggestion(suggestion)"
            >
              <span class="text-sm">{{ suggestion.icon }}</span>
              <span class="truncate">{{ suggestion.text }}</span>
              <svg
                viewBox="0 0 20 20"
                class="ml-auto h-3.5 w-3.5 shrink-0 text-slate-300 transition group-hover:text-indigo-400"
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

            <button
              type="button"
              class="mt-2 flex w-full items-center justify-center gap-2 rounded-xl border border-dashed border-indigo-200 bg-indigo-50/50 px-3 py-2.5 text-[11.5px] font-semibold text-indigo-600 transition hover:border-indigo-300 hover:bg-indigo-50"
              @click="pickImage"
            >
              <svg
                viewBox="0 0 24 24"
                class="h-4 w-4"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M4 8.5A2.5 2.5 0 0 1 6.5 6h1l1.2-1.8h6.6L16.5 6h1A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5v-8Z"
                />
                <circle cx="12" cy="12.5" r="3.2" />
              </svg>
              上传课表照片，自动导入课程
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区 -->
    <div
      class="border-t border-slate-100/90 bg-white/80 px-4 pb-safe pt-3 sm:px-5"
    >
      <div
        class="rounded-2xl border border-slate-200 bg-white p-2 shadow-sm transition focus-within:border-indigo-300 focus-within:ring-4 focus-within:ring-indigo-100/70"
      >
        <textarea
          ref="textareaRef"
          v-model="input"
          rows="1"
          maxlength="500"
          placeholder="例如：下周一至周五每晚 7 点学习英语…"
          class="max-h-[116px] min-h-[40px] w-full resize-none border-0 bg-transparent px-2 py-1.5 text-[13px] leading-relaxed text-slate-800 outline-none placeholder:text-slate-300"
          @input="resizeTextarea"
          @keydown.enter="onEnter"
        />
        <div class="flex items-center justify-between gap-2 px-1 pb-0.5">
          <div class="flex min-w-0 items-center gap-1">
            <input
              ref="fileInputRef"
              type="file"
              accept="image/*"
              class="hidden"
              @change="onFileChange"
            />
            <button
              type="button"
              class="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-slate-400 transition hover:bg-indigo-50 hover:text-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
              :disabled="busy"
              aria-label="上传课表图片"
              title="上传课表图片"
              @click="pickImage"
            >
              <svg
                viewBox="0 0 24 24"
                class="h-[18px] w-[18px]"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  d="M4 8.5A2.5 2.5 0 0 1 6.5 6h1l1.2-1.8h6.6L16.5 6h1A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5v-8Z"
                />
                <circle cx="12" cy="12.5" r="3.2" />
              </svg>
            </button>
            <span class="hidden text-[10px] text-slate-300 sm:inline"
              >Enter 发送 · Shift + Enter 换行</span
            >
          </div>
          <button
            type="button"
            class="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-md shadow-indigo-500/25 transition hover:brightness-105 active:scale-95 disabled:cursor-not-allowed disabled:opacity-40 disabled:shadow-none"
            :disabled="!input.trim() || busy"
            aria-label="发送"
            @click="send()"
          >
            <svg
              viewBox="0 0 24 24"
              class="h-4 w-4"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="M12 19V5m0 0-5.5 5.5M12 5l5.5 5.5"
              />
            </svg>
          </button>
        </div>
      </div>

      <p class="mt-2 text-center text-[9.5px] leading-relaxed text-slate-300">
        AI 可能会出错，添加后可以点击日程核对与修改
      </p>
    </div>
  </div>
</template>
