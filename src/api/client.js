const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

export const TOKEN_KEY = "shiguang.auth.token";
export const AUTH_EVENT = "shiguang:unauthorized";

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // 隐私模式下 localStorage 可能不可用
  }
}

export function clearToken() {
  setToken("");
}

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * 统一的 fetch 封装：自动附带 JWT、解析 JSON、把后端 detail 转成 Error。
 * 401 时广播事件，登录状态由 useAuth 统一清理。
 */
export async function request(
  path,
  {
    method = "GET",
    body,
    form,
    headers = {},
    auth = true,
    timeout = 30_000,
  } = {},
) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  const finalHeaders = { ...headers };
  let payload;

  if (form) {
    // FormData 由浏览器自动带 boundary，不能手动设置 Content-Type
    payload = form;
  } else if (body !== undefined) {
    finalHeaders["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  if (auth) {
    const token = getToken();
    if (token) finalHeaders.Authorization = `Bearer ${token}`;
  }

  try {
    const response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: finalHeaders,
      body: payload,
      signal: controller.signal,
    });

    const raw = await response.text();
    let data = null;
    if (raw) {
      try {
        data = JSON.parse(raw);
      } catch {
        data = null;
      }
    }

    if (!response.ok) {
      if (response.status === 401 && auth) {
        window.dispatchEvent(new CustomEvent(AUTH_EVENT));
      }
      const detail =
        (data && typeof data.detail === "string" && data.detail) ||
        (response.status === 401
          ? "登录状态已失效，请重新登录。"
          : `请求失败（HTTP ${response.status}）`);
      throw new ApiError(detail, response.status);
    }

    return data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error.name === "AbortError") {
      throw new ApiError("请求超时了，请稍后再试一次。", 0);
    }
    if (error instanceof TypeError) {
      throw new ApiError("连接不到服务器，请确认后端已启动或检查网络。", 0);
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}
