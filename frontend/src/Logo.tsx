import { useId } from "react";

/** The radar mark. Its colors come from the theme, so it always matches the page. */
export function Logo({ size }: { size: number }) {
  const id = useId();
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="var(--logo-a)" />
          <stop offset="1" stopColor="var(--logo-b)" />
        </linearGradient>
      </defs>
      <RadarMark fill={`url(#${id})`} />
    </svg>
  );
}

export function RadarMark({ fill }: { fill: string }) {
  return (
    <>
      <rect width="32" height="32" rx="9" fill={fill} />
      <circle cx="16" cy="16" r="9.5" fill="none" stroke="#fff" strokeOpacity=".35" strokeWidth="1.6" />
      <circle cx="16" cy="16" r="5" fill="none" stroke="#fff" strokeOpacity=".55" strokeWidth="1.6" />
      <path d="M16 16V6.5a9.5 9.5 0 0 1 8.2 4.7z" fill="#fff" fillOpacity=".28" />
      <path d="M16 16l7.3-6.1" stroke="#fff" strokeWidth="2" strokeLinecap="round" />
      <circle cx="16" cy="16" r="2" fill="#fff" />
      <circle cx="22.6" cy="21" r="3.4" fill="#fff" fillOpacity=".3" />
      <circle cx="22.6" cy="21" r="1.9" fill="#fff" />
    </>
  );
}
