import { useCallback, useEffect, useState } from "react";
import * as api from "./api";
import { AccessKeyForm } from "./AccessKeyForm";
import { Companies } from "./Companies";
import { EmailPreview } from "./EmailPreview";
import { Filters } from "./Filters";
import { Jobs } from "./Jobs";
import { timeAgo } from "./time";

export function App() {
  const [state, setState] = useState<api.State>();
  const [locked, setLocked] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; failed?: boolean }>();
  const [email, setEmail] = useState<api.Email>();

  /** Runs an action, then shows the fresh state. Returns whether it worked. */
  const run = useCallback(async (action?: () => Promise<string | void>) => {
    setBusy(true);
    setMessage(undefined);
    try {
      const text = await action?.();
      setState(await api.getState());
      setLocked(false);
      if (text) setMessage({ text });
      return true;
    } catch (error) {
      if (error instanceof api.AccessDenied) setLocked(true);
      else setMessage({ text: (error as Error).message, failed: true });
      // A part of the action may have worked, so show what is stored now.
      if (action) await api.getState().then(setState, () => undefined);
      return false;
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => void run(), [run]);

  const scan = () =>
    run(async () => {
      const result = await api.scan();
      const found = result.new === 0 ? "No new jobs" : `${result.new} new job${result.new === 1 ? "" : "s"}`;
      return result.failed ? `${found}. ${result.failed} of ${result.companies} boards could not be read.` : `${found}.`;
    });

  if (locked) {
    return (
      <AccessKeyForm
        onSubmit={(key) => {
          api.saveAccessKey(key);
          void run();
        }}
      />
    );
  }

  const lastScan = state?.companies.map((company) => company.scanned_at).sort().at(-1);

  return (
    <div className="page">
      <header className="top">
        <img src="/icon.svg" alt="" width="32" height="32" />
        <h1>Job Radar</h1>
        <p className="muted">{lastScan && `Last checked ${timeAgo(lastScan)}`}</p>
        <button
          onClick={() => void run(async () => setEmail(await api.previewEmail()))}
          disabled={busy || !state?.jobs.some((job) => job.status === "inbox")}
        >
          Preview email
        </button>
        <button className="primary" onClick={() => void scan()} disabled={busy || !state?.companies.length}>
          {busy ? "Working…" : "Check now"}
        </button>
      </header>

      <p className={message?.failed ? "message failed" : "message"} role="status" hidden={!message}>
        {message?.text}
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
              busy={busy}
              onMove={(job, status) => void run(async () => void (await api.setStatus(job.id, status)))}
            />
            <aside>
              <Companies
                companies={state.companies}
                busy={busy}
                onAdd={(companies) =>
                  run(async () => {
                    for (const { board, name } of companies) {
                      await api.addCompany(board, name);
                      setState(await api.getState());
                    }
                  })
                }
                onRemove={(company) => void run(async () => void (await api.removeCompany(company.id)))}
              />
            </aside>
          </div>
        </>
      ) : (
        busy && <p className="muted">Loading…</p>
      )}

      {email && <EmailPreview email={email} onClose={() => setEmail(undefined)} />}
    </div>
  );
}
