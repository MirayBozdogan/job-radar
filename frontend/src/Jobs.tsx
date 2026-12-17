import { useState } from "react";
import type { Job, Status } from "./api";
import { daysAgo } from "./time";

const TABS: { status: Status; label: string; empty: string }[] = [
  { status: "inbox", label: "Inbox", empty: "Nothing to review. New jobs that match your filters appear here." },
  { status: "saved", label: "Saved", empty: "Save a job to come back to it later." },
  { status: "applied", label: "Applied", empty: "Jobs you applied to stay here, even after they close." },
  { status: "dismissed", label: "Dismissed", empty: "Jobs you are not interested in go here." },
];

const ACTIONS: { status: Status; label: string }[] = [
  { status: "saved", label: "Save" },
  { status: "dismissed", label: "Dismiss" },
  { status: "inbox", label: "Back to inbox" },
];

type Props = {
  jobs: Job[];
  hasCompanies: boolean;
  busy: boolean;
  onMove: (job: Job, status: Status) => void;
};

export function Jobs({ jobs, hasCompanies, busy, onMove }: Props) {
  const [status, setStatus] = useState<Status>("inbox");
  const [opened, setOpened] = useState<string[]>([]);
  const tab = TABS.find((item) => item.status === status)!;
  const shown = jobs.filter((job) => job.status === status);

  const forget = (job: Job) => setOpened((ids) => ids.filter((id) => id !== job.id));

  return (
    <main>
      <nav className="tabs" aria-label="Job lists">
        {TABS.map((item) => (
          <button key={item.status} aria-pressed={item.status === status} onClick={() => setStatus(item.status)}>
            {item.label} <span>{jobs.filter((job) => job.status === item.status).length}</span>
          </button>
        ))}
      </nav>

      {shown.length === 0 && (
        <p className="empty">{hasCompanies ? tab.empty : "Follow companies to see their open jobs."}</p>
      )}

      <ul className="jobs">
        {shown.map((job) => (
          <li key={job.id}>
            <div>
              <a className="title" href={job.url} target="_blank" rel="noreferrer">
                {job.title}
              </a>
              <p className="muted">
                {job.company} · {job.location || "No location given"}
              </p>
              <p className="muted small">
                {job.closed && <strong className="closed">Closed</strong>}
                {status === "applied" && job.status_at
                  ? `Applied ${daysAgo(job.status_at)}`
                  : `Posted ${daysAgo(job.posted_at)}`}
              </p>
            </div>
            {opened.includes(job.id) && status !== "applied" ? (
              <div className="actions" role="group" aria-label={`Did you apply? ${job.title}`}>
                <span>Did you apply?</span>
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => {
                    forget(job);
                    onMove(job, "applied");
                  }}
                >
                  Yes
                </button>
                <button onClick={() => forget(job)}>Not yet</button>
              </div>
            ) : (
              <div className="actions">
                {status !== "applied" && !job.closed && (
                  <a
                    className="button primary"
                    href={job.url}
                    target="_blank"
                    rel="noreferrer"
                    aria-label={`Apply: ${job.title}`}
                    onClick={() => setOpened((ids) => [...ids, job.id])}
                  >
                    Apply
                  </a>
                )}
                {ACTIONS.filter((action) => action.status !== status).map((action) => (
                  <button
                    key={action.status}
                    onClick={() => onMove(job, action.status)}
                    disabled={busy}
                    aria-label={`${action.label}: ${job.title}`}
                  >
                    {action.label}
                  </button>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>
    </main>
  );
}
