import { useCallback, useContext, useEffect, useState } from "react";
import { Account } from "./Account";
import * as api from "./api";
import { Companies } from "./Companies";
import { EmailPreview } from "./EmailPreview";
import { codeOf } from "./failure";
import { Filters } from "./Filters";
import { Icon } from "./Icon";
import { Jobs } from "./Jobs";
import { LanguageContext, useTexts } from "./language";
import { Logo } from "./Logo";
import * as session from "./session";
import type { Language, Texts } from "./texts";
import { ThemePicker } from "./ThemePicker";
import { timeAgo } from "./time";

/** What to tell the user, written so it follows a change of language. */
type Message = { text: (t: Texts) => string; failed?: boolean };

export function Panel({ onLeave, onChangeLanguage }: { onLeave: () => void; onChangeLanguage: () => Language }) {
  const t = useTexts();
  const language = useContext(LanguageContext);
  const [state, setState] = useState<api.State>();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<Message>();
  const [email, setEmail] = useState<api.Email>();
  const [showsAccount, setShowsAccount] = useState(false);

  /** Runs an action, then shows the fresh state. Returns whether it worked. */
  const run = useCallback(
    async (action?: () => Promise<Message["text"] | void>) => {
      setBusy(true);
      setMessage(undefined);
      try {
        const text = await action?.();
        setState(await api.getState());
        if (text) setMessage({ text });
        return true;
      } catch (error) {
        const code = codeOf(error);
        if (code === "signed_out") {
          onLeave();
          return false;
        }
        setMessage({ text: (t) => t.errors[code] ?? t.errors.unknown, failed: true });
        // A part of the action may have worked, so show what is stored now.
        if (action) await api.getState().then(setState, () => undefined);
        return false;
      } finally {
        setBusy(false);
      }
    },
    [onLeave],
  );

  useEffect(() => void run(), [run]);

  const scan = () =>
    run(async () => {
      const result = await api.scan();
      return (t) =>
        [t.newJobs(result.new), result.failed ? t.failedBoards(result.failed, result.companies) : ""].join(" ").trim();
    });

  const follow = (companies: api.NewCompany[]) =>
    run(async () => {
      for (const company of companies) {
        await api.followCompany(company);
        setState(await api.getState());
      }
    });

  const changeLanguage = () => {
    const next = onChangeLanguage();
    // Emails follow the language of the panel.
    if (state?.user.wants_email) void run(async () => void (await api.saveSettings(true, next)));
  };

  const lastScan = state?.companies.map((company) => company.scanned_at).sort().at(-1);

  return (
    <div className="page">
      <header className="top">
        <Logo size={36} />
        <div className="brand">
          <h1>Job Radar</h1>
          <p>{lastScan && t.checked(timeAgo(lastScan, language))}</p>
        </div>
        <ThemePicker />
        <button className="ghost" onClick={changeLanguage}>
          <Icon name="globe" />
          <span className="label">{t.otherLanguage}</span>
        </button>
        <button className="ghost" onClick={() => setShowsAccount(true)} disabled={!state}>
          <Icon name="user" />
          <span className="label">{t.account}</span>
        </button>
        <button
          className={busy ? "primary spinning" : "primary"}
          onClick={() => void scan()}
          disabled={busy || !state?.companies.length}
        >
          <Icon name="refresh" />
          {busy ? t.working : t.checkNow}
        </button>
      </header>

      <p className={message?.failed ? "message failed" : "message"} role="status" hidden={!message}>
        {message?.text(t)}
      </p>

      {state ? (
        <>
          <Filters
            filters={state.filters}
            fields={state.fields}
            busy={busy}
            onSave={(filters) => void run(async () => void (await api.saveFilters(filters)))}
          />
          <div className="columns">
            <Jobs
              jobs={state.jobs}
              hasCompanies={state.companies.length > 0}
              keywords={state.filters.keywords}
              busy={busy}
              onMove={(job, status) => void run(async () => void (await api.setStatus(job.id, status)))}
            />
            <aside>
              <Companies
                companies={state.companies}
                suggestions={state.suggestions}
                busy={busy}
                onFollow={follow}
                onUnfollow={(company) => void run(async () => void (await api.unfollowCompany(company.id)))}
              />
            </aside>
          </div>
        </>
      ) : (
        busy && <p className="muted">{t.loading}</p>
      )}

      {state && showsAccount && (
        <Account
          user={state.user}
          busy={busy}
          onClose={() => setShowsAccount(false)}
          onWantsEmail={(wanted) => void run(async () => void (await api.saveSettings(wanted, language)))}
          onPreview={() => {
            setShowsAccount(false);
            void run(async () => setEmail(await api.previewEmail(language)));
          }}
          onSignOut={() => {
            void session.signOut();
            onLeave();
          }}
          onDelete={() => {
            setShowsAccount(false);
            void run(async () => {
              await api.deleteAccount();
              await session.deleteUser();
            });
          }}
        />
      )}
      {email && <EmailPreview email={email} onClose={() => setEmail(undefined)} />}
    </div>
  );
}
