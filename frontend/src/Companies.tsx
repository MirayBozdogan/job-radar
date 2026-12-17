import { useState } from "react";
import type { Company } from "./api";

const SUGGESTIONS = [
  { id: "lever.trendyol", board: "trendyol", name: "Trendyol" },
  { id: "lever.dreamgames", board: "dreamgames", name: "Dream Games" },
  { id: "lever.peakgames", board: "peakgames", name: "Peak Games" },
  { id: "lever.picus", board: "picus", name: "Picus Security" },
  { id: "lever.commencis", board: "commencis", name: "Commencis" },
  { id: "lever.insiderone", board: "insiderone", name: "Insider One" },
];

type Props = {
  companies: Company[];
  busy: boolean;
  onAdd: (board: string, name?: string) => Promise<boolean>;
  onRemove: (company: Company) => void;
};

export function Companies({ companies, busy, onAdd, onRemove }: Props) {
  const [board, setBoard] = useState("");
  const suggestions = SUGGESTIONS.filter((item) => !companies.some((company) => company.id === item.id));

  return (
    <section>
      <h2>Companies</h2>
      <ul className="companies">
        {companies.map((company) => (
          <li key={company.id}>
            <div>
              {company.name}
              <p className={company.error ? "small failed" : "muted small"}>
                {company.error ?? `${company.shown_jobs} of ${company.open_jobs} jobs match`}
              </p>
            </div>
            <button
              className="quiet"
              disabled={busy}
              onClick={() => onRemove(company)}
              aria-label={`Stop following ${company.name}`}
            >
              Remove
            </button>
          </li>
        ))}
      </ul>

      <form
        className="inline"
        onSubmit={async (event) => {
          event.preventDefault();
          if (await onAdd(board)) setBoard("");
        }}
      >
        <label htmlFor="board">Greenhouse or Lever link, or short name</label>
        <input
          id="board"
          value={board}
          onChange={(event) => setBoard(event.target.value)}
          placeholder="jobs.lever.co/company"
          required
        />
        <button disabled={busy}>Follow</button>
      </form>

      {suggestions.length > 0 && (
        <div className="chips" role="group" aria-label="Suggested companies">
          {suggestions.map((item) => (
            <button key={item.id} disabled={busy} onClick={() => void onAdd(item.board, item.name)}>
              + {item.name}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
