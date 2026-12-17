import { useEffect, useId, useRef, type ReactNode } from "react";
import { useTexts } from "./language";

type Props = { title: string; note?: string; children: ReactNode; onClose: () => void };

export function Dialog({ title, note, children, onClose }: Props) {
  const t = useTexts();
  const dialog = useRef<HTMLDialogElement>(null);
  const id = useId();

  useEffect(() => dialog.current?.showModal(), []);

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby={id}>
      <header>
        <div>
          <h2 id={id}>{title}</h2>
          {note && <p className="muted small">{note}</p>}
        </div>
        <button onClick={() => dialog.current?.close()}>{t.close}</button>
      </header>
      {children}
    </dialog>
  );
}
