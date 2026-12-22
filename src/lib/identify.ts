import { z } from "zod";
import { FINISHES, MAX_NAME_LENGTH, TEMPLATES } from "./catalogue";

/** The contract between the form and the AI fill route. */

export const IDENTIFY_PATH = "/api/identify";

export const identifyRequest = z
  .object({
    /** JPEG or WebP data URL. The form sends at most 1568px, well under the limit. */
    photo: z
      .string()
      .max(4_000_000)
      .regex(/^data:image\/(jpeg|webp|png);base64,[A-Za-z0-9+/]+=*$/)
      .nullable(),
    name: z.string().trim().max(MAX_NAME_LENGTH * 2),
  })
  .refine((r) => r.photo !== null || r.name.length > 0);

export const identifyResult = z.object({
  make: z.string().nullable(),
  model: z.string().nullable(),
  year: z.number().int().nullable(),
  template: z.enum(TEMPLATES).nullable(),
  finish: z.enum(FINISHES).nullable(),
});

export type Identified = z.infer<typeof identifyResult>;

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
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const message = (body as { error?: unknown } | null)?.error;
    throw new IdentifyError(typeof message === "string" ? message : OFFLINE);
  }
  const result = identifyResult.safeParse(body);
  if (!result.success) throw new IdentifyError("The AI sent back something unreadable. Try again, or fill it in by hand.");
  return result.data;
}
