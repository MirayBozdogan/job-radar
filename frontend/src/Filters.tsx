import { useState } from "react";
import type { Field, Filters as FilterLists } from "./api";

const LISTS: { name: "keywords" | "excluded" | "locations"; label: string; empty: string }[] = [
  { name: "keywords", label: "Also show titles with", empty: "No extra words" },
  { name: "excluded", label: "Hide titles with", empty: "Nothing hidden" },
  { name: "locations", label: "Location", empty: "Any location" },
];

type Props = { filters: FilterLists; fields: Field[]; busy: boolean; onSave: (filters: FilterLists) => void };

export function Filters({ filters, fields, busy, onSave }: Props) {
  // On a phone the open filters would push the jobs off the screen.
  const [startsOpen] = useState(() => matchMedia("(min-width: 861px)").matches || filters.fields.length === 0);

  const toggle = (id: string) =>
    onSave({
      ...filters,
      fields: filters.fields.includes(id) ? filters.fields.filter((other) => other !== id) : [...filters.fields, id],
    });

  return (
    <details className="filters" open={startsOpen}>
      <summary>
        <h2>Filters</h2>
      </summary>
      <fieldset>
        <legend>What kind of work are you looking for?</legend>
        <div className="chips">
          {fields.map((field) => (
            <button
              key={field.id}
              aria-pressed={filters.fields.includes(field.id)}
              disabled={busy}
              onClick={() => toggle(field.id)}
            >
              {field.label} <span>{field.jobs}</span>
            </button>
          ))}
        </div>
      </fieldset>
      <div>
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
      </div>
    </details>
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
      className="inline"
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
