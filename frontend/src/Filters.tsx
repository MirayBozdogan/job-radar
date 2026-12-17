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

  // A choice is a whole field, like "engineering", or one of its areas, like "engineering.mechanical".
  const fieldOf = (choice: string) => choice.split(".")[0];
  const chosen = (fieldId: string) => filters.fields.some((choice) => fieldOf(choice) === fieldId);
  const save = (fields: string[]) => onSave({ ...filters, fields });

  const toggleField = (fieldId: string) =>
    save(
      chosen(fieldId)
        ? filters.fields.filter((choice) => fieldOf(choice) !== fieldId)
        : [...filters.fields, fieldId],
    );

  // Choosing an area narrows the field to it. With no area left, the whole field is chosen again.
  const toggleArea = (fieldId: string, areaId: string) => {
    if (!filters.fields.includes(areaId)) {
      save([...filters.fields.filter((choice) => choice !== fieldId), areaId]);
      return;
    }
    const rest = filters.fields.filter((choice) => choice !== areaId);
    save(rest.some((choice) => fieldOf(choice) === fieldId) ? rest : [...rest, fieldId]);
  };

  const chooseWholeField = (fieldId: string) =>
    save([...filters.fields.filter((choice) => fieldOf(choice) !== fieldId), fieldId]);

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
              aria-pressed={chosen(field.id)}
              disabled={busy}
              onClick={() => toggleField(field.id)}
            >
              {t.fields[field.id]} <span>{field.jobs}</span>
            </button>
          ))}
        </div>
        {fields
          .filter((field) => chosen(field.id) && field.areas.length > 0)
          .map((field) => (
            <div key={field.id} className="areas" role="group" aria-label={t.fields[field.id]}>
              <strong>{t.fields[field.id]}</strong>
              <div className="chips">
                <button
                  aria-pressed={filters.fields.includes(field.id)}
                  disabled={busy}
                  onClick={() => chooseWholeField(field.id)}
                >
                  {t.allAreas} <span>{field.jobs}</span>
                </button>
                {field.areas.map((area) => (
                  <button
                    key={area.id}
                    aria-pressed={filters.fields.includes(area.id)}
                    disabled={busy}
                    onClick={() => toggleArea(field.id, area.id)}
                  >
                    {t.areas[area.id]} <span>{area.jobs}</span>
                  </button>
                ))}
              </div>
            </div>
          ))}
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
