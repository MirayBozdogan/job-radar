import { useEffect, useRef, useState } from "react";
import { Icon } from "./Icon";
import { useTexts } from "./language";
import { savedTheme, saveTheme, THEMES } from "./theme";

export function ThemePicker() {
  const t = useTexts();
  const [theme, setTheme] = useState(savedTheme);
  const menu = useRef<HTMLDetailsElement>(null);

  // A click anywhere else closes the menu.
  useEffect(() => {
    const close = (event: PointerEvent) => {
      if (menu.current && !menu.current.contains(event.target as Node)) menu.current.open = false;
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, []);

  return (
    <details className="themes" ref={menu}>
      <summary className="button ghost">
        <Icon name="palette" />
        <span className="label">{t.theme}</span>
      </summary>
      <div role="group" aria-label={t.theme}>
        {THEMES.map((item) => (
          <button
            key={item}
            type="button"
            aria-pressed={item === theme}
            onClick={() => {
              saveTheme(item);
              setTheme(item);
              if (menu.current) menu.current.open = false;
            }}
          >
            <span className="swatch" data-theme={item} />
            {t.themes[item]}
          </button>
        ))}
      </div>
    </details>
  );
}
