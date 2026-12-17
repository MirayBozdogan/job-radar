import type { Language } from "./texts";

const DAY = 86_400_000;

function ago(amount: number, unit: Intl.RelativeTimeFormatUnit, language: Language) {
  return new Intl.RelativeTimeFormat(language, { numeric: "auto" }).format(-amount, unit);
}

/** "today", "yesterday", "3 days ago", "2 months ago" */
export function daysAgo(date: string, language: Language) {
  const days = Math.max(Math.floor((Date.now() - Date.parse(date)) / DAY), 0);
  if (days < 30) return ago(days, "day", language);
  if (days < 365) return ago(Math.floor(days / 30), "month", language);
  return ago(Math.floor(days / 365), "year", language);
}

/** "now", "12 minutes ago", "3 hours ago", then days */
export function timeAgo(date: string, language: Language) {
  const minutes = Math.floor((Date.now() - Date.parse(date)) / 60_000);
  if (minutes < 1) return ago(0, "second", language);
  if (minutes < 60) return ago(minutes, "minute", language);
  if (minutes < 1440) return ago(Math.floor(minutes / 60), "hour", language);
  return daysAgo(date, language);
}
