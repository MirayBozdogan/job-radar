import { useContext, useState } from "react";
import type { Job, Status } from "./api";
import { LanguageContext, useTexts } from "./language";
import { Avatar, Icon } from "./Icon";
import { daysAgo } from "./time";

const STATUSES = ["inbox", "saved", "applied", "dismissed"] as const;
const MOVES = ["saved", "dismissed", "inbox"] as const;

type Props = {
  jobs: Job[];
  hasCompanies: boolean;
  keywords: string[];
  busy: boolean;
  onMove: (job: Job, status: Status) => void;
};

export function Jobs({ jobs, hasCompanies, keywords, busy, onMove }: Props) {
  const t = useTexts();
  const language = useContext(LanguageContext);
  const [status, setStatus] = useState<Status>("inbox");
  const [opened, setOpened] = useState<string[]>([]);
  const shown = jobs.filter((job) => job.status === status);

  const forget = (job: Job) => setOpened((ids) => ids.filter((id) => id !== job.id));

  return (
    <main>
      <nav className="tabs" aria-label={t.jobLists}>
        {STATUSES.map((item) => (
          <button key={item} aria-pressed={item === status} onClick={() => setStatus(item)}>
            {t.tabs[item]} <span>{jobs.filter((job) => job.status === item).length}</span>
          </button>
        ))}
      </nav>

      {shown.length === 0 && (
        <p className="empty">
          {!hasCompanies && status === "inbox"
            ? t.noCompanies
            : status === "inbox" && keywords.length > 0
              ? t.noneWithWords(keywords)
              : t.empty[status]}
        </p>
      )}

      <ul className="jobs">
        {shown.map((job) => (
          <li key={job.id}>
            <Avatar name={job.company} />
            <div className="about">
              <a className="title" href={job.url} target="_blank" rel="noreferrer">
                {job.title}
              </a>
              <p className="company">{job.company}</p>
              <p className="meta">
                {job.closed && <strong className="closed">{t.closed}</strong>}
                <span>
                  <Icon name="pin" />
                  {job.location || t.noLocation}
                </span>
                <span>
                  <Icon name="clock" />
                  {status === "applied" && job.status_at
                    ? t.appliedAt(daysAgo(job.status_at, language))
                    : t.posted(daysAgo(job.posted_at, language))}
                </span>
              </p>
            </div>
            {opened.includes(job.id) && status !== "applied" ? (
              <div className="actions" role="group" aria-label={`${t.didYouApply} ${job.title}`}>
                <span>{t.didYouApply}</span>
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => {
                    forget(job);
                    onMove(job, "applied");
                  }}
                >
                  {t.yes}
                </button>
                <button onClick={() => forget(job)}>{t.notYet}</button>
              </div>
            ) : (
              <div className="actions">
                {status !== "applied" && !job.closed && (
                  <a
                    className="button primary"
                    href={job.url}
                    target="_blank"
                    rel="noreferrer"
                    aria-label={`${t.apply}: ${job.title}`}
                    onClick={() => setOpened((ids) => [...ids, job.id])}
                  >
                    {t.apply}
                    <Icon name="open" />
                  </a>
                )}
                {MOVES.filter((move) => move !== status).map((move) => (
                  <button
                    key={move}
                    onClick={() => onMove(job, move)}
                    disabled={busy}
                    aria-label={`${t.moveTo[move]}: ${job.title}`}
                  >
                    <Icon name={move} />
                    {t.moveTo[move]}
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
