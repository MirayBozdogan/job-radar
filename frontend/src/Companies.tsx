import { useState } from "react";
import type { Company } from "./api";

type NewCompany = { board: string; name?: string };

const SUGGESTIONS = [
  { id: "smartrecruiters.accorhotel", board: "jobs.smartrecruiters.com/AccorHotel", name: "Accor Hotels" },
  { id: "smartrecruiters.boschgroup", board: "jobs.smartrecruiters.com/BoschGroup", name: "Bosch" },
  { id: "lever.trendyol", board: "jobs.lever.co/trendyol", name: "Trendyol" },
  { id: "smartrecruiters.deliveryhero", board: "jobs.smartrecruiters.com/DeliveryHero", name: "Delivery Hero" },
  { id: "smartrecruiters.abbvie", board: "jobs.smartrecruiters.com/AbbVie", name: "AbbVie" },
  { id: "smartrecruiters.eurofins", board: "jobs.smartrecruiters.com/Eurofins", name: "Eurofins" },
  { id: "lever.insiderone", board: "jobs.lever.co/insiderone", name: "Insider One" },
  { id: "lever.dreamgames", board: "jobs.lever.co/dreamgames", name: "Dream Games" },
  { id: "lever.peakgames", board: "jobs.lever.co/peakgames", name: "Peak Games" },
  { id: "lever.picus", board: "jobs.lever.co/picus", name: "Picus Security" },
  { id: "lever.commencis", board: "jobs.lever.co/commencis", name: "Commencis" },
];

type Props = {
  companies: Company[];
  busy: boolean;
  onAdd: (companies: NewCompany[]) => Promise<boolean>;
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
          if (await onAdd([{ board }])) setBoard("");
        }}
      >
        <label htmlFor="board">Link to its job board, or short name</label>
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
          {suggestions.length > 1 && (
            <button className="primary" disabled={busy} onClick={() => void onAdd(suggestions)}>
              Follow all {suggestions.length}
            </button>
          )}
          {suggestions.map((item) => (
            <button key={item.id} disabled={busy} onClick={() => void onAdd([item])}>
              + {item.name}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
