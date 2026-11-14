<script setup>
import { computed, ref } from "vue";
import { useAuth } from "../composables/useAuth";

const { login, register, busy } = useAuth();

const mode = ref("login");
const username = ref("");
const password = ref("");
const confirmPassword = ref("");
const showPassword = ref(false);
const error = ref("");

const isRegister = computed(() => mode.value === "register");
const title = computed(() => (isRegister.value ? "创建账号" : "欢迎回来"));
const subtitle = computed(() =>
  isRegister.value
    ? "注册后你的日程会安全地保存在账号里"
    : "登录后继续查看和管理你的日程",
);

function switchMode(next) {
  if (mode.value === next) return;
  mode.value = next;
  error.value = "";
  confirmPassword.value = "";
}

async function submit() {
  if (busy.value) return;
  error.value = "";

  const name = username.value.trim();
  if (!name) {
    error.value = "请输入用户名";
    return;
  }
  if (isRegister.value && name.length < 2) {
    error.value = "用户名至少需要 2 个字符";
    return;
  }
  if (!password.value) {
    error.value = "请输入密码";
    return;
  }
  if (isRegister.value && password.value.length < 6) {
    error.value = "密码至少需要 6 位";
    return;
  }
  if (isRegister.value && password.value !== confirmPassword.value) {
    error.value = "两次输入的密码不一致";
    return;
  }

  try {
    if (isRegister.value) await register(name, password.value);
    else await login(name, password.value);
    // 登录成功后 App 会根据 user 状态自动切换到日历
  } catch (err) {
    error.value = err?.message || "操作失败，请稍后再试。";
  }
}
</script>

<template>
  <div
    class="relative flex h-full min-h-0 flex-1 items-center justify-center overflow-y-auto px-4 py-8 sm:px-6"
  >
    <!-- 背景装饰 -->
    <div
      class="pointer-events-none absolute inset-0 overflow-hidden"
      aria-hidden="true"
    >
      <div
        class="absolute -left-24 top-[-12%] h-[360px] w-[360px] rounded-full bg-indigo-200/50 blur-[110px]"
      />
      <div
        class="absolute -right-24 bottom-[-15%] h-[420px] w-[420px] rounded-full bg-violet-200/50 blur-[120px]"
      />
      <div
        class="absolute left-1/2 top-1/3 h-[220px] w-[220px] -translate-x-1/2 rounded-full bg-sky-100/60 blur-[100px]"
      />
    </div>

    <div class="relative w-full max-w-[420px] animate-fade-up">
      <!-- 品牌 -->
      <div class="mb-6 flex flex-col items-center text-center">
        <div
          class="relative flex h-14 w-14 items-center justify-center rounded-[20px] bg-gradient-to-br from-indigo-500 via-indigo-500 to-violet-500 shadow-xl shadow-indigo-500/30"
        >
          <svg
            viewBox="0 0 24 24"
            class="h-7 w-7 text-white"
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
            class="absolute -right-1.5 -top-1.5 flex h-5 w-5 items-center justify-center rounded-full bg-white shadow"
          >
            <svg
              viewBox="0 0 12 12"
              class="h-3.5 w-3.5 text-amber-400"
              fill="currentColor"
            >
              <path d="M6 0l1.4 4.6L12 6l-4.6 1.4L6 12 4.6 7.4 0 6l4.6-1.4L6 0Z" />
            </svg>
          </span>
        </div>
        <h1 class="mt-4 text-[24px] font-semibold tracking-tight text-slate-900">
          拾光日程
        </h1>
        <p class="mt-1 text-[12px] text-slate-400">
          说一句话，或拍一张课表，日程自动排好
        </p>
      </div>

      <!-- 表单卡片 -->
      <div
        class="rounded-[26px] border border-white/80 bg-white/95 p-5 shadow-[0_28px_80px_-30px_rgba(79,70,229,0.35)] backdrop-blur-xl sm:p-6"
      >
        <div class="flex rounded-xl bg-slate-100/90 p-1">
          <button
            type="button"
            class="h-9 flex-1 rounded-lg text-[12.5px] font-semibold transition"
            :class="
              !isRegister
                ? 'bg-white text-indigo-600 shadow-sm'
                : 'text-slate-400 hover:text-slate-600'
            "
            @click="switchMode('login')"
          >
            登录
          </button>
          <button
            type="button"
            class="h-9 flex-1 rounded-lg text-[12.5px] font-semibold transition"
            :class="
              isRegister
                ? 'bg-white text-indigo-600 shadow-sm'
                : 'text-slate-400 hover:text-slate-600'
            "
            @click="switchMode('register')"
          >
            注册
          </button>
        </div>

        <div class="mt-5">
          <h2 class="text-[18px] font-semibold tracking-tight text-slate-900">
            {{ title }}
          </h2>
          <p class="mt-0.5 text-[11.5px] text-slate-400">{{ subtitle }}</p>
        </div>

        <form class="mt-5 space-y-4" @submit.prevent="submit">
          <label class="block">
            <span class="mb-1.5 block text-[11.5px] font-semibold text-slate-600">
              用户名
            </span>
            <input
              v-model="username"
              type="text"
              maxlength="20"
              autocomplete="username"
              placeholder="2-20 位中文、字母、数字或下划线"
              class="h-11 w-full rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 text-[13px] text-slate-800 outline-none transition placeholder:text-slate-300 focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100/70"
            />
          </label>

          <label class="block">
            <span class="mb-1.5 block text-[11.5px] font-semibold text-slate-600">
              密码
            </span>
            <div class="relative">
              <input
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                maxlength="64"
                :autocomplete="isRegister ? 'new-password' : 'current-password'"
                :placeholder="isRegister ? '至少 6 位' : '请输入密码'"
                class="h-11 w-full rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 pr-11 text-[13px] text-slate-800 outline-none transition placeholder:text-slate-300 focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100/70"
              />
              <button
                type="button"
                class="absolute right-1.5 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
                :aria-label="showPassword ? '隐藏密码' : '显示密码'"
                @click="showPassword = !showPassword"
              >
                <svg
                  v-if="showPassword"
                  viewBox="0 0 24 24"
                  class="h-4 w-4"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    d="M3 3l18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 5.2A9.7 9.7 0 0 1 12 5c5 0 9 4.5 9 7 0 .9-.6 2-1.6 3.1M6.3 6.4C4.3 7.7 3 9.5 3 12c0 2.5 4 7 9 7 1.4 0 2.7-.4 3.8-1"
                  />
                </svg>
                <svg
                  v-else
                  viewBox="0 0 24 24"
                  class="h-4 w-4"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    d="M3 12c0-2.5 4-7 9-7s9 4.5 9 7-4 7-9 7-9-4.5-9-7Z"
                  />
                  <circle cx="12" cy="12" r="2.6" />
                </svg>
              </button>
            </div>
          </label>

          <label v-if="isRegister" class="block">
            <span class="mb-1.5 block text-[11.5px] font-semibold text-slate-600">
              确认密码
            </span>
            <input
              v-model="confirmPassword"
              type="password"
              maxlength="64"
              autocomplete="new-password"
              placeholder="再输入一次密码"
              class="h-11 w-full rounded-xl border border-slate-200 bg-slate-50/60 px-3.5 text-[13px] text-slate-800 outline-none transition placeholder:text-slate-300 focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100/70"
            />
          </label>

          <p
            v-if="error"
            class="rounded-lg bg-rose-50 px-3 py-2 text-[11.5px] font-medium text-rose-600"
          >
            {{ error }}
          </p>

          <button
            type="submit"
            :disabled="busy"
            class="flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 text-[13px] font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:brightness-105 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60"
          >
            <span
              v-if="busy"
              class="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white"
            />
            {{ isRegister ? "创建账号" : "登录" }}
          </button>
        </form>

        <p class="mt-4 text-center text-[11px] text-slate-400">
          {{ isRegister ? "已经有账号了？" : "还没有账号？" }}
          <button
            type="button"
            class="font-semibold text-indigo-500 transition hover:text-indigo-600"
            @click="switchMode(isRegister ? 'login' : 'register')"
          >
            {{ isRegister ? "直接登录" : "免费注册" }}
          </button>
        </p>
      </div>

      <div class="mt-5 flex flex-wrap items-center justify-center gap-2">
        <span
          class="rounded-full border border-white/80 bg-white/70 px-2.5 py-1 text-[10.5px] font-medium text-slate-500 shadow-sm backdrop-blur"
          >✨ AI 文字排日程</span
        >
        <span
          class="rounded-full border border-white/80 bg-white/70 px-2.5 py-1 text-[10.5px] font-medium text-slate-500 shadow-sm backdrop-blur"
          >📷 课表拍照导入</span
        >
        <span
          class="rounded-full border border-white/80 bg-white/70 px-2.5 py-1 text-[10.5px] font-medium text-slate-500 shadow-sm backdrop-blur"
          >☁️ 多设备同步</span
        >
      </div>
    </div>
  </div>
</template>
