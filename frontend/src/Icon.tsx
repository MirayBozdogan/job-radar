import type { CSSProperties } from "react";

// Small line icons, drawn for this panel. They sit next to text, so screen readers skip them.
const PATHS = {
  pin: ["M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z", "M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z"],
  clock: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M12 7v5l3 2"],
  saved: ["M6 4h12v17l-6-4-6 4z"],
  dismissed: [
    "M3 3l18 18",
    "M10.6 6.1A9.8 9.8 0 0 1 12 6c5 0 9 6 9 6a16 16 0 0 1-2.6 3.2",
    "M6.6 7.6C4.4 9.1 3 12 3 12s4 6 9 6a9 9 0 0 0 4.3-1.1",
  ],
  inbox: ["M4 13h4l1.5 3h5l1.5-3h4", "M4 13l2.5-8h11L20 13v6H4z"],
  open: ["M14 4h6v6", "M20 4l-9 9", "M19 14v5H5V5h5"],
  refresh: ["M20 11a8 8 0 1 0-2.3 5.7", "M20 4v7h-7"],
  user: ["M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M4 20c1.5-4 4.5-6 8-6s6.5 2 8 6"],
  globe: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M3 12h18", "M12 3c2.5 3 2.5 15 0 18M12 3c-2.5 3-2.5 15 0 18"],
  check: ["M5 12l5 5 9-10"],
  filter: ["M4 5h16l-6 7.5V19l-4 2v-8.5z"],
  palette: [
    "M12 3a9 9 0 0 0 0 18c1.2 0 1.8-.8 1.8-1.7 0-1.1-1-1.4-1-2.4 0-1 .8-1.7 1.8-1.7H17a4 4 0 0 0 4-4c0-4.5-4-8.2-9-8.2z",
    "M7.5 11.5h.01M10 7.5h.01M15 7.5h.01",
  ],
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name }: { name: IconName }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      {PATHS[name].map((path) => (
        <path key={path} d={path} />
      ))}
    </svg>
  );
}

/** The first letter of a company, on a color that is always the same for that company. */
export function Avatar({ name }: { name: string }) {
  const hue = [...name].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 360, 7);
  return (
    <span className="avatar" style={{ "--hue": hue } as CSSProperties} aria-hidden="true">
      {name.trim().charAt(0).toLocaleUpperCase()}
    </span>
  );
}
