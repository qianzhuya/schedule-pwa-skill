import { request } from "./client";

/** 文字解析日程：后端会直接把解析结果保存到当前账号。 */
export function parseSchedule(message, timezone) {
  return request("/api/parse-schedule", {
    method: "POST",
    body: { message, timezone },
    timeout: 70_000,
  });
}

/** 课表图片 OCR 导入：图片 → 百度 OCR → DeepSeek 课表解析 → 落库。 */
export function importScheduleFromImage(file, timezone) {
  const form = new FormData();
  form.append("file", file, file.name || "timetable.jpg");
  form.append("timezone", timezone);
  return request("/api/ocr/import-schedule", {
    method: "POST",
    form,
    timeout: 120_000,
  });
}

export function listEvents({ from, to } = {}) {
  const params = new URLSearchParams();
  if (from) params.set("from", from);
  if (to) params.set("to", to);
  const query = params.toString();
  return request(`/api/events${query ? `?${query}` : ""}`);
}

export function createEvent(payload) {
  return request("/api/events", { method: "POST", body: payload });
}

export function createEventsBulk(events) {
  return request("/api/events/bulk", { method: "POST", body: { events } });
}

export function updateEvent(id, payload) {
  return request(`/api/events/${id}`, { method: "PUT", body: payload });
}

export function deleteEvent(id) {
  return request(`/api/events/${id}`, { method: "DELETE" });
}
