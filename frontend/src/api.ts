export type Status = "inbox" | "saved" | "applied" | "dismissed";

export type Job = {
  id: string;
  title: string;
  company: string;
  location: string;
  url: string;
  posted_at: string;
  first_seen: string;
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

export type Field = { id: string; label: string; jobs: number };
export type Filters = { fields: string[]; keywords: string[]; excluded: string[]; locations: string[] };
export type State = { companies: Company[]; fields: Field[]; filters: Filters; jobs: Job[] };
export type ScanResult = { companies: number; failed: number; new: number };
export type Email = { subject: string; html: string };

const KEY = "job-radar-access-key";

export class AccessDenied extends Error {}

export function saveAccessKey(key: string) {
  localStorage.setItem(KEY, key);
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: { "Content-Type": "application/json", "X-Access-Key": localStorage.getItem(KEY) ?? "" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Job Radar could not be reached. Check your connection and try again.");
  }
  const data = await response.json().catch(() => ({}));
  if (response.status === 401) throw new AccessDenied(data.error);
  if (!response.ok) throw new Error(data.error ?? "Something went wrong. Try again.");
  return data;
}

const id = encodeURIComponent;

export const getState = () => call<State>("GET", "/state");
export const addCompany = (board: string, name?: string) => call("POST", "/companies", { board, name });
export const removeCompany = (companyId: string) => call("DELETE", `/companies/${id(companyId)}`);
export const setStatus = (jobId: string, status: Status) => call("POST", `/jobs/${id(jobId)}/status`, { status });
export const saveFilters = (filters: Filters) => call("PUT", "/filters", filters);
export const scan = () => call<ScanResult>("POST", "/scan");
export const previewEmail = () => call<Email>("GET", "/email-preview");
