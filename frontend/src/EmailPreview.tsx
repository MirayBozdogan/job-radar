import { useEffect, useRef } from "react";
import type { Email } from "./api";

export function EmailPreview({ email, onClose }: { email: Email; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => dialog.current?.showModal(), []);

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="subject">
      <header>
        <div>
          <h2 id="subject">{email.subject}</h2>
          <p className="muted small">An example made from your inbox. New jobs are emailed like this.</p>
        </div>
        <button onClick={() => dialog.current?.close()}>Close</button>
      </header>
      <iframe title="Email" sandbox="" srcDoc={email.html} />
    </dialog>
  );
}
