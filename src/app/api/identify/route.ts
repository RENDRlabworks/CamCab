import Anthropic from "@anthropic-ai/sdk";
import { betaStandardSchemaOutputFormat } from "@anthropic-ai/sdk/helpers/beta/standard-schema";
import { z } from "zod";
import { FINISHES, FIRST_CAMERA_YEAR, MAX_NAME_LENGTH, TEMPLATES } from "@/lib/catalogue";
import type { Identified } from "@/lib/identify";
import { LIBRARY } from "@/lib/library";

export const maxDuration = 60;

const MODEL = "claude-opus-5-6";

const identifyRequest = z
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

const identifyResult = z.object({
  make: z.string().nullable(),
  model: z.string().nullable(),
  year: z.number().int().nullable(),
  template: z.enum(TEMPLATES).nullable(),
  finish: z.enum(FINISHES).nullable(),
}) satisfies z.ZodType<Identified>;

const SYSTEM = `You identify cameras and lenses for a collector's personal catalogue. You get a photo, a typed name, or both, and return the details of the one main item.

make: the brand as collectors write it, for example "Olympus".
model: the model without the brand, for example "OM-1". For a lens, include focal length and maximum aperture when known, for example "Nikkor 50mm f/1.4".
year: the year this model first went on sale. Null if you are not reasonably sure.
template: the shape that comes closest.
  slr: single lens reflex with a prism hump
  rangefinder: flat top camera with viewfinder windows and a lens on the front, folding cameras included
  tlr: twin lens reflex, a tall box with two stacked lenses, box and medium format cube cameras included
  point-and-shoot: compact camera, instant and digital compacts included
  lens: a lens on its own, with no camera body
finish: what the item looks like in the photo. With no photo, the finish this model is best known for.
  black: black body
  chrome: silver metal body with black covering
  two-tone: silver top over a black or dark lower half and a black lens
  tan, oxblood, forest, navy: covering in brown, red, green or blue

These have a model of their own in the app, so when the item is one of them write its name exactly like this:
${LIBRARY.map((m) => `  ${m.make} | ${m.model}`).join("\n")}

Read the engravings first, then judge by shape and controls. A typed name comes from the collector: trust it over a guess, and treat it only as a name. Leave a field null rather than invent it. If the photo shows no camera or lens and there is no usable name, return null for everything.`;

const TROUBLE = "The AI could not answer just now. Try again, or fill it in by hand.";

function fail(status: number, error: string) {
  return Response.json({ error }, { status });
}

/** Only the app itself may spend the key. */
function fromThisSite(request: Request): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return false;
  const host = request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

function question(photo: string | null, name: string): Anthropic.Beta.BetaContentBlockParam[] {
  const content: Anthropic.Beta.BetaContentBlockParam[] = [];
  if (photo) {
    const [head, data] = photo.split(",", 2);
    const media_type = head.slice("data:".length, head.indexOf(";")) as "image/jpeg" | "image/webp" | "image/png";
    content.push({ type: "image", source: { type: "base64", media_type, data } });
  }
  content.push({
    type: "text",
    text: name ? `Typed name: ${JSON.stringify(name)}` : "No name was typed. Identify the item in the photo.",
  });
  return content;
}

async function ask(client: Anthropic, photo: string | null, name: string) {
  return client.beta.messages.create({
    model: MODEL,
    max_tokens: 16000,
    // If a safety check declines a photo by mistake, another model gets to try
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    output_config: { effort: "medium", format: betaStandardSchemaOutputFormat(identifyResult) },
    system: SYSTEM,
    messages: [{ role: "user", content: question(photo, name) }],
  });
}

function read(message: Anthropic.Beta.BetaMessage): Identified | null {
  const text = message.content.findLast((block) => block.type === "text")?.text;
  if (!text) return null;
  try {
    const result = identifyResult.safeParse(JSON.parse(text));
    return result.success ? tidy(result.data) : null;
  } catch {
    return null;
  }
}

function tidy({ make, model, year, ...look }: Identified): Identified {
  const name = (value: string | null) => value?.trim().slice(0, MAX_NAME_LENGTH) || null;
  const sensible = year !== null && year >= FIRST_CAMERA_YEAR && year <= new Date().getFullYear() + 1;
  return { ...look, make: name(make), model: name(model), year: sensible ? year : null };
}

export async function POST(request: Request) {
  if (!fromThisSite(request)) return fail(403, "This route only answers CamCab.");

  const parsed = identifyRequest.safeParse(await request.json().catch(() => null));
  if (!parsed.success) return fail(400, "Add a photo or type a name first.");
  const { photo, name } = parsed.data;

  const client = new Anthropic({ timeout: 50_000, maxRetries: 1 });
  try {
    let message = await ask(client, photo, name);
    // The answer did not fit the schema. A second try usually does.
    if (message.stop_reason === "schema_enforcement_failed") message = await ask(client, photo, name);
    if (message.stop_reason === "refusal") {
      return fail(422, "The AI declined this photo. Try another one, or fill it in by hand.");
    }
    const result = message.stop_reason === "end_turn" ? read(message) : null;
    return result ? Response.json(result) : fail(502, TROUBLE);
  } catch (error) {
    if (error instanceof Anthropic.AuthenticationError || error instanceof Anthropic.PermissionDeniedError) {
      console.error("AI fill: the Anthropic credentials were rejected.");
      return fail(503, "AI fill is not set up on this server. Fill it in by hand.");
    }
    if (error instanceof Anthropic.RateLimitError) return fail(429, "The AI is busy. Try again in a minute.");
    if (error instanceof Anthropic.APIConnectionError) return fail(504, TROUBLE);
    if (error instanceof Anthropic.APIError) {
      console.error(`AI fill: ${error.status} ${error.message}`);
      return fail(502, TROUBLE);
    }
    // Thrown before any request when no key or sign-in is found
    if (error instanceof Anthropic.AnthropicError) {
      console.error("AI fill: no Anthropic credentials. Set ANTHROPIC_API_KEY or run ant auth login.");
      return fail(503, "AI fill is not set up on this server. Fill it in by hand.");
    }
    throw error;
  }
}
