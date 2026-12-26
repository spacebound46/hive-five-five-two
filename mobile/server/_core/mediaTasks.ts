import { z } from "zod/v4";

const catalog = z.object({
  object: z.literal("list"),
  data: z.array(
    z.looseObject({
      id: z.string().min(1),
      name: z.string().optional(),
      description: z.string().optional(),
      required_membership: z.string().optional(),
      tags: z.array(z.string()).optional(),
      status: z.string().optional(),
      architecture: z
        .object({ output_modalities: z.array(z.string()) })
        .optional(),
      model_type: z.string().optional(),
      operations: z
        .array(
          z.object({
            name: z.string(),
            description: z.string().optional(),
            input_schema: z.record(z.string(), z.unknown()),
            runtime_constraints: z.array(z.string()).optional(),
          }),
        )
        .optional(),
    }),
  ),
});

const taskId = z.string().regex(/^[A-Za-z0-9_-]{1,64}$/);
const outputUrl = z.url({ protocol: /^https$/ });
const task = z.object({
  object: z.literal("media.task"),
  id: taskId,
  model: z.string().min(1),
  kind: z.enum(["video", "3d_generation"]),
  created_at: z.number(),
  status: z.enum(["pending", "running", "succeeded", "failed", "unknown"]),
  error: z.object({ code: z.string(), message: z.string() }).optional(),
  outputs: z
    .array(
      z.object({
        type: z.enum(["video", "model_3d"]),
        url: outputUrl,
        mime_type: z.string().optional(),
        duration_seconds: z.number().optional(),
        format: z.string().optional(),
        preview_url: outputUrl.optional(),
      }),
    )
    .optional(),
});
export type MediaTask = z.infer<typeof task>;

export class ForgeApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly retryAfter: string | null,
  ) {
    super(`Forge request failed (${status}): ${code}`);
  }
}

async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  submission?: { key?: string; body: string; responseLimit?: number },
): Promise<T> {
  // Only existing media/catalog calls support legacy Expo aliases. Decisions
  // require the current canonical server credential pair; never mix pairs.
  const MANUS_API_URL = process.env.MANUS_API_URL;
  const MANUS_API_KEY = process.env.MANUS_API_KEY;
  const [base, key] =
    path !== "decisions" &&
    MANUS_API_URL === undefined &&
    MANUS_API_KEY === undefined
      ? [process.env.BUILT_IN_FORGE_API_URL, process.env.BUILT_IN_FORGE_API_KEY]
      : [MANUS_API_URL, MANUS_API_KEY];
  if (!base || !key)
    throw new Error("Forge server credentials are not configured");
  const response = await fetch(`${base.replace(/\/+$/, "")}/v1/${path}`, {
    method: submission ? "POST" : "GET",
    headers: {
      Authorization: `Bearer ${key}`,
      ...(submission && {
        "Content-Type": "application/json",
        ...(submission.key && { "Idempotency-Key": submission.key }),
      }),
    },
    body: submission?.body,
    redirect: "error",
    signal: AbortSignal.timeout(30_000),
  });
  const payload = await (
    submission?.responseLimit
      ? readBoundedJson(response, submission.responseLimit)
      : response.json()
  ).catch((error: unknown) => {
    // A 202 can precede a lost body. Preserve transport errors for same-key recovery.
    if (response.ok && !(error instanceof SyntaxError)) throw error;
    return null;
  });
  const parsed = schema.safeParse(payload);
  // A failed/unknown media.task is a valid result, not an HTTP error to retry.
  if (
    response.ok &&
    parsed.success &&
    (!payload.error ||
      (path !== "decisions" &&
        (payload.status === "failed" || payload.status === "unknown")))
  ) {
    return parsed.data;
  }
  const code =
    typeof payload?.error === "string"
      ? payload.error
      : (payload?.error?.code ?? payload?.code);
  const fallback = response.ok ? "invalid_response" : "request_failed";
  throw new ForgeApiError(
    response.status,
    typeof code === "string" && /^[a-z][a-z_]{1,63}$/.test(code)
      ? code
      : fallback,
    response.headers.get("Retry-After"),
  );
}

/** Unlike listLLMModels(), this catalog defaults to all output modalities.
 * Tags and status are metadata, not proof that a generation API is available. */
export function listModels({
  outputModalities = ["all"],
  include = [],
}: {
  outputModalities?: readonly (
    | "text"
    | "image"
    | "transcription"
    | "video"
    | "3d"
    | "music"
    | "audio"
    | "speech"
    | "decisions"
    | "all"
  )[];
  include?: readonly "operations"[];
} = {}) {
  const query = new URLSearchParams({
    output_modalities: outputModalities.join(","),
  });
  if (include.includes("operations")) query.set("include", "operations");
  return request(`models?${query}`, catalog);
}

// Only the endpoint's wire fields belong here. Select a live operation and check
// its input_schema and runtime_constraints before calling; never fill defaults.
const nonBlank = z.string().regex(/\S/);
const imageUrl = z.string().refine((value) => {
  if (!/^https?:\/\//i.test(value) || !URL.canParse(value)) return false;
  const url = new URL(value);
  return !url.username && !url.password;
}, "Expected an HTTP(S) image URL without credentials");
const videoImage = z.union([
  imageUrl,
  z.string().regex(/^data:image\/[^,]+;base64,.+/),
]);
const common = {
  model: nonBlank,
  negative_prompt: z.string().optional(),
  seed: z.int32().optional(),
};
const video = z
  .strictObject({
    ...common,
    prompt: nonBlank.optional(),
    image_url: videoImage.optional(),
    image_urls: z
      .array(z.strictObject({ url: videoImage, role: z.string().optional() }))
      .min(1)
      .optional(),
    duration_seconds: z.int32().positive().optional(),
    aspect_ratio: z.string().optional(),
    resolution: z.string().optional(),
    generate_audio: z.boolean().optional(),
  })
  .refine(
    (v) =>
      !!(v.prompt || v.image_url || v.image_urls) &&
      !(v.image_url && v.image_urls),
    "Provide a video prompt or images, using only one image input form",
  );
const generation3D = z
  .strictObject({
    ...common,
    prompt: nonBlank.optional(),
    image_url: imageUrl.optional(),
    texture: z.boolean().optional(),
    pbr: z.boolean().optional(),
    texture_quality: z.string().optional(),
    geometry_quality: z.string().optional(),
    face_limit: z.int().positive().optional(),
    quad: z.boolean().optional(),
    smart_low_poly: z.boolean().optional(),
    generate_parts: z.boolean().optional(),
  })
  .refine(
    (v) =>
      Boolean(v.prompt) !== Boolean(v.image_url) &&
      !(v.prompt && /(^|\/)image\//.test(v.model)) &&
      !(v.image_url && /(^|\/)text\//.test(v.model)),
    "Use prompt alone for text-to-3D or image_url alone for image-to-3D",
  );

// Persist one opaque key per logical request with its owner before submitting.
// No automatic retries: a lost response requires the original body and key.
async function submit(path: string, input: unknown, key: string) {
  if (typeof key !== "string" || !/^[!-~]{1,128}$/.test(key)) {
    throw new Error("Invalid Idempotency-Key");
  }
  const body = JSON.stringify(input);
  if (Buffer.byteLength(body) > 64 * 1024)
    throw new Error("Media request exceeds 64 KiB");
  return request(path, task, { key, body });
}

export async function createVideoTask(
  input: z.input<typeof video>,
  idempotencyKey: string,
) {
  return submit("videos", video.parse(input), idempotencyKey);
}

export async function create3DTask(
  input: z.input<typeof generation3D>,
  idempotencyKey: string,
) {
  return submit("3d/generations", generation3D.parse(input), idempotencyKey);
}

/** Check the app user's ownership first. Only GET refreshes signed output URLs. */
export async function getMediaTask(id: string) {
  const result = await request(`tasks/${taskId.parse(id)}`, task);
  if (result.id !== id) throw new Error("Mismatched media task ID");
  return result;
}

// Bound decision responses while reading, not after buffering an untrusted body.
async function readBoundedJson(response: Response, limit: number) {
  const reader = response.body?.getReader();
  if (!reader) return null;
  const chunks: Uint8Array[] = [];
  let size = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) {
        await reader.cancel();
        throw new ForgeApiError(response.status, "invalid_response", null);
      }
      chunks.push(value);
    }
    return JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } finally {
    reader.releaseLock();
  }
}

const decisionObject = z
  .record(z.string(), z.json())
  .refine(
    (value) => Object.keys(value).length > 0,
    "Expected a nonempty object",
  );
const decisionInput = z.strictObject({
  model: z
    .string()
    .min(1)
    .refine((value) => value.trim() === value),
  state: z.union([
    z.string(),
    z.record(z.string(), z.json()),
    z.array(z.json()),
  ]),
  questions: z
    .record(z.string().regex(/\S/), decisionObject)
    .refine(
      (value) => Object.keys(value).length > 0,
      "Expected at least one question",
    ),
});
const tokenCount = z.number().int().nonnegative().max(Number.MAX_SAFE_INTEGER);
const decisionUsage = z
  .object({
    input_tokens: tokenCount.optional(),
    output_tokens: tokenCount.optional(),
    total_input_tokens: tokenCount.optional(),
    total_output_tokens: tokenCount.optional(),
    total_tokens: tokenCount,
  })
  .refine((value) => {
    const input = value.input_tokens ?? value.total_input_tokens;
    const output = value.output_tokens ?? value.total_output_tokens;
    return (
      input !== undefined &&
      output !== undefined &&
      value.total_tokens > 0 &&
      input + output === value.total_tokens &&
      (value.input_tokens === undefined ||
        value.total_input_tokens === undefined ||
        value.input_tokens === value.total_input_tokens) &&
      (value.output_tokens === undefined ||
        value.total_output_tokens === undefined ||
        value.output_tokens === value.total_output_tokens)
    );
  });
// Whitelist public result fields; strip internal cost, accounts and diagnostics.
const decisionResult = z.object({
  answers: z.record(
    z.string(),
    z.object({
      type: z.enum(["noul", "choice", "score", "refusal"]),
      noul: z.number().min(0).max(1).optional(),
      choice: z.string().optional(),
      score: z.number().nonnegative().optional(),
      refusal: z.string().optional(),
    }),
  ),
  usage: decisionUsage,
});
export type DecisionInput = z.input<typeof decisionInput>;
export type DecisionResult = z.infer<typeof decisionResult>;

function decisionBody(input: DecisionInput) {
  const value = decisionInput.parse(input);
  let images = 0;
  if (Array.isArray(value.state)) {
    for (const part of value.state) {
      if (!part || typeof part !== "object" || Array.isArray(part)) continue;
      if (part.type === "input_image" || part.type === "image")
        throw new Error("Invalid decision image");
      if (part.type !== "image_url" && part.image_url === undefined) continue;
      const image = part.image_url;
      if (
        part.type !== "image_url" ||
        Object.keys(part).length !== 2 ||
        !image ||
        typeof image !== "object" ||
        Array.isArray(image) ||
        Object.keys(image).some((key) => key !== "url" && key !== "detail") ||
        (image.detail !== undefined &&
          !["auto", "low", "high", "original"].includes(
            String(image.detail),
          )) ||
        typeof image.url !== "string"
      )
        throw new Error("Invalid decision image");
      const match =
        /^data:image\/(png|jpeg|webp);base64,([A-Za-z0-9+/]+={0,2})$/.exec(
          image.url,
        );
      if (!match || match[2].length > 4 * Math.ceil((1024 * 1024) / 3))
        throw new Error("Invalid decision image");
      const bytes = Buffer.from(match[2], "base64");
      if (
        !bytes.length ||
        bytes.length > 1024 * 1024 ||
        bytes.toString("base64") !== match[2] ||
        !(match[1] === "png"
          ? bytes
              .subarray(0, 8)
              .equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))
          : match[1] === "jpeg"
            ? bytes.subarray(0, 3).equals(Buffer.from([255, 216, 255]))
            : bytes.length >= 12 &&
              bytes.toString("ascii", 0, 4) === "RIFF" &&
              bytes.toString("ascii", 8, 12) === "WEBP")
      )
        throw new Error("Invalid decision image");
      images++;
    }
  }
  if (images > 4 || (images > 0 && value.model !== "gpt-6-luna-decisions"))
    throw new Error("Invalid decision images");
  const body = JSON.stringify(value);
  if (Buffer.byteLength(body) > (images ? 6 : 2) * 1024 * 1024)
    throw new Error("Decision request is too large");
  return { value, body };
}

/** Server-only, opt-in: authorize the app user and guard duplicate submits first.
 * Use an available decisions catalog ID. One attempt, no chat fallback or retries.
 * Answers (including refusal) are untrusted data, never authorization to act.
 */
export async function invokeDecision(
  input: DecisionInput,
): Promise<DecisionResult> {
  let parsed: ReturnType<typeof decisionBody>;
  try {
    parsed = decisionBody(input);
  } catch {
    throw new ForgeApiError(0, "invalid_request", null);
  }
  try {
    const result = await request("decisions", decisionResult, {
      body: parsed.body,
      responseLimit: 2 * 1024 * 1024,
    });
    const keys = Object.keys(parsed.value.questions);
    if (
      Object.keys(result.answers).length !== keys.length ||
      keys.some((key) => {
        const answer = result.answers[key];
        const question = parsed.value.questions[key];
        if (!answer) return true;
        if (answer.type === "refusal") return false;
        if (answer.type !== question.type) return true;
        if (answer.type === "noul") return answer.noul === undefined;
        if (answer.type === "choice")
          return (
            answer.choice === undefined ||
            !question.criteria ||
            typeof question.criteria !== "object" ||
            Array.isArray(question.criteria) ||
            !Object.hasOwn(question.criteria, answer.choice)
          );
        return (
          answer.score === undefined ||
          !Array.isArray(question.criteria) ||
          answer.score > question.criteria.length - 1
        );
      })
    )
      throw new ForgeApiError(200, "invalid_response", null);
    return result;
  } catch (error) {
    if (error instanceof ForgeApiError) throw error;
    // Transport, timeout and configuration errors must not expose request data.
    throw new ForgeApiError(0, "request_failed", null);
  }
}
