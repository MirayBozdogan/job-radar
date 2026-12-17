import { useState } from "react";
import type { User } from "./api";
import { Dialog } from "./Dialog";
import { useTexts } from "./language";

type Props = {
  user: User;
  busy: boolean;
  onClose: () => void;
  onWantsEmail: (wanted: boolean) => void;
  onPreview: () => void;
  onSignOut: () => void;
  onDelete: () => void;
};

export function Account({ user, busy, onClose, onWantsEmail, onPreview, onSignOut, onDelete }: Props) {
  const t = useTexts();
  const [deleting, setDeleting] = useState(false);

  return (
    <Dialog title={t.account} note={user.email} onClose={onClose}>
      <div className="account">
        <label>
          <input
            type="checkbox"
            checked={user.wants_email}
            disabled={busy}
            onChange={(event) => onWantsEmail(event.target.checked)}
          />
          {t.wantsEmail}
        </label>
        <div className="actions">
          <button onClick={onPreview} disabled={busy}>
            {t.previewEmail}
          </button>
          <button onClick={onSignOut}>{t.signOut}</button>
          {!deleting && <button onClick={() => setDeleting(true)}>{t.deleteAccount}</button>}
        </div>
        {deleting && (
          <div role="alert">
            <p>{t.deleteWarning}</p>
            <div className="actions">
              <button className="danger" onClick={onDelete} disabled={busy}>
                {t.deleteConfirm}
              </button>
              <button onClick={() => setDeleting(false)}>{t.cancel}</button>
            </div>
          </div>
        )}
      </div>
    </Dialog>
  );
}
