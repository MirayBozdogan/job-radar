const format = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
const DAY = 86_400_000;

/** "today", "yesterday", "3 days ago", "2 months ago" */
export function daysAgo(date: string) {
  const days = Math.floor((Date.now() - Date.parse(date)) / DAY);
  if (days < 30) return format.format(-Math.max(days, 0), "day");
  if (days < 365) return format.format(-Math.floor(days / 30), "month");
  return format.format(-Math.floor(days / 365), "year");
}

/** "just now", "12 minutes ago", "3 hours ago", then days */
export function timeAgo(date: string) {
  const minutes = Math.floor((Date.now() - Date.parse(date)) / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return format.format(-minutes, "minute");
  if (minutes < 1440) return format.format(-Math.floor(minutes / 60), "hour");
  return daysAgo(date);
}
