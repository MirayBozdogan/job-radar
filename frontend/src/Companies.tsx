import { useState } from "react";
import type { Company, NewCompany, Suggestion } from "./api";
import { useTexts } from "./language";

type Props = {
  companies: Company[];
  suggestions: Suggestion[];
  busy: boolean;
  onFollow: (companies: NewCompany[]) => Promise<boolean>;
  onUnfollow: (company: Company) => void;
};

export function Companies({ companies, suggestions, busy, onFollow, onUnfollow }: Props) {
  const t = useTexts();
  const [board, setBoard] = useState("");

  return (
    <section>
      <h2>{t.companies}</h2>
      <ul className="companies">
        {companies.map((company) => (
          <li key={company.id}>
            <div>
              {company.name}
              <p className={company.error ? "small failed" : "muted small"}>
                {company.error
                  ? (t.errors[company.error] ?? t.errors.unknown)
                  : t.matching(company.shown_jobs, company.open_jobs)}
              </p>
            </div>
            <button
              className="quiet"
              disabled={busy}
              onClick={() => onUnfollow(company)}
              aria-label={t.unfollow(company.name)}
            >
              {t.remove}
            </button>
          </li>
        ))}
      </ul>

      <form
        className="inline"
        onSubmit={async (event) => {
          event.preventDefault();
          if (await onFollow([{ board }])) setBoard("");
        }}
      >
        <label htmlFor="board">{t.boardLabel}</label>
        <input
          id="board"
          value={board}
          onChange={(event) => setBoard(event.target.value)}
          placeholder="jobs.lever.co/company"
          required
        />
        <button disabled={busy}>{t.follow}</button>
      </form>

      {suggestions.length > 0 && (
        <div className="chips" role="group" aria-label={t.suggested}>
          {suggestions.length > 1 && (
            <button
              className="primary"
              disabled={busy}
              onClick={() => void onFollow(suggestions.map((item) => ({ suggestion: item.id })))}
            >
              {t.followAll(suggestions.length)}
            </button>
          )}
          {suggestions.map((item) => (
            <button key={item.id} disabled={busy} onClick={() => void onFollow([{ suggestion: item.id }])}>
              + {item.name}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
