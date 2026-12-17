import type { Email } from "./api";
import { Dialog } from "./Dialog";
import { useTexts } from "./language";

export function EmailPreview({ email, onClose }: { email: Email; onClose: () => void }) {
  const t = useTexts();

  return (
    <Dialog title={email.subject} note={t.previewNote} onClose={onClose}>
      <iframe title={t.previewEmail} sandbox="" srcDoc={email.html} />
    </Dialog>
  );
}
