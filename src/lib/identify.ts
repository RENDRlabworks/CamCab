import type { Finish, Template } from "./catalogue";

/** The contract between the form and the AI fill route. */

export const IDENTIFY_PATH = "/api/identify";

/** What the route answers. It has checked every field, so the form does not check again. */
export interface Identified {
  make: string | null;
  model: string | null;
  year: number | null;
  template: Template | null;
  finish: Finish | null;
}

export class IdentifyError extends Error {}

const OFFLINE = "Could not reach the AI. Check your connection, or fill it in by hand.";

export async function identify(photo: string | null, name: string, signal: AbortSignal): Promise<Identified> {
  let response: Response;
  try {
    response = await fetch(IDENTIFY_PATH, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ photo, name }),
      signal,
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new IdentifyError(OFFLINE);
  }
  const body: (Partial<Identified> & { error?: unknown }) | null = await response.json().catch(() => null);
  if (signal.aborted) throw signal.reason;
  // Without JSON the answer came from something in between, such as a hotel's sign-in page
  if (!response.ok || !body) throw new IdentifyError(typeof body?.error === "string" ? body.error : OFFLINE);
  return body as Identified;
}
