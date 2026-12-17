import { useState } from "react";
import type { Field, Filters as FilterLists } from "./api";
import { useTexts } from "./language";

const LISTS = [
  { name: "keywords", empty: "noKeywords" },
  { name: "excluded", empty: "noExcluded" },
  { name: "locations", empty: "noLocations" },
] as const;

type Props = { filters: FilterLists; fields: Field[]; busy: boolean; onSave: (filters: FilterLists) => void };

export function Filters({ filters, fields, busy, onSave }: Props) {
  const t = useTexts();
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
        <h2>{t.filters}</h2>
      </summary>
      <fieldset>
        <legend>{t.kindOfWork}</legend>
        <div className="chips">
          {fields.map((field) => (
            <button
              key={field.id}
              aria-pressed={filters.fields.includes(field.id)}
              disabled={busy}
              onClick={() => toggle(field.id)}
            >
              {t.fields[field.id]} <span>{field.jobs}</span>
            </button>
          ))}
        </div>
      </fieldset>
      <div>
        {LISTS.map(({ name, empty }) => (
          <WordList
            key={name}
            id={name}
            label={t[name]}
            empty={t[empty]}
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
  const t = useTexts();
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
            aria-label={t.removeWord(item)}
          >
            {item} ×
          </button>
        ))}
      </div>
      <input id={id} value={word} maxLength={60} onChange={(event) => setWord(event.target.value)} />
      <button disabled={busy}>{t.add}</button>
    </form>
  );
}
