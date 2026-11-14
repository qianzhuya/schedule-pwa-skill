import { request } from "./client";

export function register(username, password) {
  return request("/api/auth/register", {
    method: "POST",
    body: { username, password },
    auth: false,
  });
}

export function login(username, password) {
  return request("/api/auth/login", {
    method: "POST",
    body: { username, password },
    auth: false,
  });
}

export function fetchMe() {
  return request("/api/auth/me");
}
