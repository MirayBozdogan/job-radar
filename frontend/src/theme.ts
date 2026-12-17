export const THEMES = ["dark", "light", "pink", "forest"] as const;
export type Theme = (typeof THEMES)[number];

const KEY = "job-radar-theme";

export function savedTheme(): Theme {
  const theme = localStorage.getItem(KEY);
  return THEMES.find((item) => item === theme) ?? "dark";
}

export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme;
}

export function saveTheme(theme: Theme) {
  localStorage.setItem(KEY, theme);
  applyTheme(theme);
}
