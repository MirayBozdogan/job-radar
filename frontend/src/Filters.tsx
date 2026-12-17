import { useState } from "react";
import type { Filters as FilterLists } from "./api";

const LISTS: { name: keyof FilterLists; label: string; empty: string }[] = [
  { name: "keywords", label: "Title has any of", empty: "Any title" },
  { name: "excluded", label: "Title has none of", empty: "Nothing excluded" },
  { name: "locations", label: "Location is any of", empty: "Any location" },
];

type Props = { filters: FilterLists; busy: boolean; onSave: (filters: FilterLists) => void };

export function Filters({ filters, busy, onSave }: Props) {
  return (
    <section>
      <h2>Filters</h2>
      {LISTS.map(({ name, label, empty }) => (
        <WordList
          key={name}
          id={name}
          label={label}
          empty={empty}
          words={filters[name]}
          busy={busy}
          onChange={(words) => onSave({ ...filters, [name]: words })}
        />
      ))}
    </section>
  );
}

type WordListProps = {
  id: string;
  label: string;
  empty: string;
  words: string[];
  busy: boolean;
  onChange: (words: string[]) => void;
};

function WordList({ id, label, empty, words, busy, onChange }: WordListProps) {
  const [word, setWord] = useState("");

  return (
    <form
      className="inline words"
      onSubmit={(event) => {
        event.preventDefault();
        if (!word.trim()) return;
        onChange([...words, word.trim()]);
        setWord("");
      }}
    >
      <label htmlFor={id}>{label}</label>
      <div className="chips">
        {words.length === 0 && <span className="muted small">{empty}</span>}
        {words.map((item) => (
          <button
            key={item}
            type="button"
            disabled={busy}
            onClick={() => onChange(words.filter((other) => other !== item))}
            aria-label={`Remove ${item}`}
          >
            {item} ×
          </button>
        ))}
      </div>
      <input id={id} value={word} maxLength={60} onChange={(event) => setWord(event.target.value)} />
      <button disabled={busy}>Add</button>
    </form>
  );
}
