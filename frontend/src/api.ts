import { Failure, send } from "./failure";
import { idToken } from "./session";
import type { Language } from "./texts";

export type Status = "inbox" | "saved" | "applied" | "dismissed";

export type Job = {
  id: string;
  title: string;
  company: string;
  location: string;
  url: string;
  posted_at: string;
  status: Status;
  status_at?: string;
  closed?: boolean;
};

export type Company = {
  id: string;
  name: string;
  open_jobs: number;
  shown_jobs: number;
  scanned_at: string;
  error: string | null;
};

export type Field = { id: string; jobs: number; areas: { id: string; jobs: number }[] };
export type Suggestion = { id: string; name: string };
export type User = { email: string; wants_email: boolean };
export type Filters = { fields: string[]; keywords: string[]; excluded: string[]; locations: string[] };
export type State = {
  user: User;
  companies: Company[];
  suggestions: Suggestion[];
  fields: Field[];
  filters: Filters;
  jobs: Job[];
};
export type ScanResult = { companies: number; failed: number; new: number };
export type Email = { subject: string; html: string };

/** A company from the suggestions, or a link or short name the user typed. */
export type NewCompany = { suggestion: string } | { board: string };

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await send(`/api${path}`, {
    method,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${await idToken()}` },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (response.status === 401) throw new Failure("signed_out");
  if (!response.ok) throw new Failure(data.error ?? "unknown");
  return data;
}

const id = encodeURIComponent;

export const getState = () => call<State>("GET", "/state");
export const followCompany = (company: NewCompany) => call("POST", "/companies", company);
export const unfollowCompany = (companyId: string) => call("DELETE", `/companies/${id(companyId)}`);
export const setStatus = (jobId: string, status: Status) => call("POST", `/jobs/${id(jobId)}/status`, { status });
export const saveFilters = (filters: Filters) => call("PUT", "/filters", filters);
export const saveSettings = (wants_email: boolean, language: Language) =>
  call("PUT", "/settings", { wants_email, language });
export const scan = () => call<ScanResult>("POST", "/scan");
export const previewEmail = (language: Language) => call<Email>("GET", `/email-preview?language=${language}`);
export const deleteAccount = () => call("DELETE", "/account");
