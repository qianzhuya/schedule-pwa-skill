// 优先级颜色与文案集中管理，日历和对话卡片共用。
export const PRIORITY_OPTIONS = ["高", "中", "低"];

export const PRIORITY_STYLES = {
  高: {
    label: "高优先级",
    accent: "#f43f5e",
    bg: "#fff1f2",
    border: "#fecdd3",
    text: "#be123c",
    solid: "border-rose-200 bg-rose-50 text-rose-600",
    dot: "#f43f5e",
  },
  中: {
    label: "中优先级",
    accent: "#6366f1",
    bg: "#eef2ff",
    border: "#c7d2fe",
    text: "#4338ca",
    solid: "border-indigo-200 bg-indigo-50 text-indigo-600",
    dot: "#6366f1",
  },
  低: {
    label: "低优先级",
    accent: "#10b981",
    bg: "#ecfdf5",
    border: "#a7f3d0",
    text: "#047857",
    solid: "border-emerald-200 bg-emerald-50 text-emerald-600",
    dot: "#10b981",
  },
};

export function getPriorityStyle(priority) {
  return PRIORITY_STYLES[priority] || PRIORITY_STYLES["中"];
}

export function normalizePriority(priority) {
  const value = String(priority || "")
    .trim()
    .toLowerCase();
  if (["高", "high", "高优先级"].includes(value)) return "高";
  if (["低", "low", "低优先级"].includes(value)) return "低";
  return "中";
}
