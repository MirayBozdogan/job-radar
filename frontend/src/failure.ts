/** An error the user should see. The code is a key of `errors` in texts.ts. */
export class Failure extends Error {
  constructor(readonly code: string) {
    super(code);
  }
}

export function codeOf(error: unknown) {
  return error instanceof Failure ? error.code : "unknown";
}

export async function send(url: string, init: RequestInit) {
  try {
    return await fetch(url, init);
  } catch {
    throw new Failure("offline");
  }
}
