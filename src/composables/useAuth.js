import { computed, ref } from "vue";
import { AUTH_EVENT, clearToken, getToken, setToken } from "../api/client";
import {
  fetchMe,
  login as apiLogin,
  register as apiRegister,
} from "../api/auth";

// 单例状态：整个应用（含小组件页）共享同一份登录信息
const user = ref(null);
const token = ref(getToken());
const ready = ref(false);
const busy = ref(false);

function clearSession() {
  token.value = "";
  user.value = null;
  clearToken();
}

/** 页面加载时用本地 token 换取用户信息 */
async function bootstrap() {
  if (ready.value) return;
  if (!token.value) {
    ready.value = true;
    return;
  }
  try {
    user.value = await fetchMe();
  } catch {
    clearSession();
  } finally {
    ready.value = true;
  }
}

async function login(username, password) {
  busy.value = true;
  try {
    const data = await apiLogin(username, password);
    setToken(data.access_token);
    token.value = data.access_token;
    user.value = data.user;
    return data.user;
  } finally {
    busy.value = false;
  }
}

async function register(username, password) {
  busy.value = true;
  try {
    const data = await apiRegister(username, password);
    setToken(data.access_token);
    token.value = data.access_token;
    user.value = data.user;
    return data.user;
  } finally {
    busy.value = false;
  }
}

function logout() {
  clearSession();
}

// 任意请求返回 401 时自动退出登录
if (typeof window !== "undefined") {
  window.addEventListener(AUTH_EVENT, clearSession);
}

export function useAuth() {
  const isLoggedIn = computed(() => Boolean(user.value));
  return {
    user,
    token,
    ready,
    busy,
    isLoggedIn,
    bootstrap,
    login,
    register,
    logout,
  };
}
