import dayjs from "dayjs";
import "dayjs/locale/zh-cn";

dayjs.locale("zh-cn");

export const DATETIME_STORAGE = "YYYY-MM-DDTHH:mm:ss";
export const DATETIME_INPUT = "YYYY-MM-DDTHH:mm";

/** 把日历/后端的 ISO 时间转成 <input type="datetime-local"> 需要的格式 */
export function toInputValue(value) {
  const date = dayjs(value);
  return date.isValid() ? date.format(DATETIME_INPUT) : "";
}

/** datetime-local 的值补上秒，避免不同浏览器格式不一致 */
export function fromInputValue(value) {
  if (!value) return "";
  return dayjs(value).format(DATETIME_STORAGE);
}

/** 统一的本地时间字符串，不带时区后缀，FullCalendar 会按本地时间解析 */
export function toLocalISO(value) {
  return dayjs(value).format(DATETIME_STORAGE);
}

/** 对话卡片里的时间展示：同一天显示 11-16 19:00–20:00 */
export function formatEventTime(start, end) {
  const from = dayjs(start);
  const to = dayjs(end);
  if (!from.isValid()) return "待定";
  if (!to.isValid() || from.isSame(to, "day")) {
    return `${from.format("MM-DD HH:mm")}${to.isValid() ? `–${to.format("HH:mm")}` : ""}`;
  }
  return `${from.format("MM-DD HH:mm")} – ${to.format("MM-DD HH:mm")}`;
}

export function formatDateCN(value) {
  const date = dayjs(value);
  return date.isValid() ? date.format("M月D日 ddd") : "";
}
