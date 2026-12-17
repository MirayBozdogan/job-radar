import { useState } from "react";

export function AccessKeyForm({ onSubmit }: { onSubmit: (key: string) => void }) {
  const [key, setKey] = useState("");

  return (
    <form
      className="access"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(key.trim());
      }}
    >
      <h1>Job Radar</h1>
      <label htmlFor="key">Access key</label>
      <input
        id="key"
        type="password"
        autoComplete="current-password"
        value={key}
        onChange={(event) => setKey(event.target.value)}
        required
        autoFocus
      />
      <button className="primary">Open</button>
    </form>
  );
}
