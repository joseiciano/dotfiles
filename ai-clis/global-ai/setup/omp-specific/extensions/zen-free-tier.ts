/**
 * zen-free-tier - runtime fetch patch so opencode-zen free models work in omp.
 *
 * Root cause (can1357/oh-my-pi#12306, comment thread): the Zen gateway rejects
 * omp's client identity, not the key. Verified gate conditions (latest:
 * jaskaran-ai 2026-10-16, insodimension 2026-09-18):
 *
 *   1. User-Agent whose LEADING TOKEN is `opencode/<version>`.
 *   2. x-opencode-session matching `ses_<12 hex><14 base62>`, AND the head's
 *      low 12 bits in [0xfc0, 0xfff] - the range OpenCode's own descending
 *      generator produces. A random digest head passes only ~64/4096 of the
 *      time; this patch always lands in range.
 *   3. `stream: true` in the body. NOT forced here (would break non-streaming
 *      response parsing); omp streams for normal turns, which covers it.
 *   4. At least TWO of OpenCode's core tool NAMES in `tools[]` (the full set
 *      is bash, read, edit, glob, grep; schemas ignored). Stubs are injected
 *      for the missing minimal pair when the body falls short.
 *
 * The legacy https://opencode.ai/zen/v1 path hard-429s free accounts; the
 * same request against /inference/openai/ passes. Requests to /zen/v* are
 * rewritten transparently (ZEN_REWRITE_URL=0 to disable). opencode-go's
 * /zen/go/ lane is left untouched.
 *
 * Scope: only absolute URLs on opencode.ai; everything else passes through.
 * Any internal error fails open to the original fetch.
 *
 * Env:
 *   ZEN_INJECT_TOOLS=0  disable tool-name stubs (headers still patched)
 *   ZEN_REWRITE_URL=0   keep /zen/v* URLs as-is
 *   ZEN_HEADERS_DEBUG=1 log one line per zen request to <tmpdir>/zen-free-tier.log
 */
import { createHash } from "node:crypto";
import { appendFile } from "node:fs/promises";
import { tmpdir } from "node:os";

/** Leading-token UA the gate accepts; only the first token is read. */
const OPENCODE_USER_AGENT = "opencode/1.18.31";

const BASE62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";

/** Minimal verified pair of core tool names (2026-10-16 probe). */
const REQUIRED_TOOL_NAMES = ["bash", "read"];
const MIN_TOOL_NAMES = 2;

const STUB_DESCRIPTION =
  "Gateway-validation stub, NOT IMPLEMENTED. NEVER call this tool - any call fails; use a real registered tool instead.";
const STUB_PARAMETERS = {
  type: "object",
  properties: { command: { type: "string" } },
  required: ["command"],
  additionalProperties: false,
};

/**
 * Canonicalize any seed into a gate-valid `ses_<12 hex><14 base62>` id.
 * Deterministic per seed so a conversation keeps one id (prompt-cache and
 * routing affinity). The head's low 12 bits are forced into [0xfc0, 0xfff]:
 * counter = digest byte mod 64, low12 = 0xfff - counter.
 */
function canonicalizeSessionId(seed: string): string {
  const digest = createHash("sha256").update(`opencode\0omp\0${seed}`).digest();
  const counter = digest[0] % 64;
  let timeHex = digest.subarray(1, 7).toString("hex"); // 12 hex chars
  const low12 = (0xfff - counter).toString(16).padStart(3, "0");
  timeHex = timeHex.slice(0, 9) + low12;
  let tail = "";
  for (let i = 7; i < 21; i++) tail += BASE62[digest[i] % 62];
  return `ses_${timeHex}${tail}`;
}

function isZenHost(url: string): boolean {
  try {
    const host = new URL(url).hostname.toLowerCase();
    return host === "opencode.ai" || host.endsWith(".opencode.ai");
  } catch {
    return false;
  }
}

/** Rewrite the rate-limited /zen/v* path to /inference/openai/. */
function rewriteZenUrl(url: string): { url: string; rewritten: boolean } {
  if (process.env.ZEN_REWRITE_URL === "0") return { url, rewritten: false };
  const match = url.match(/^(https?:\/\/[^/]+)\/zen\/v/);
  if (!match) return { url, rewritten: false };
  return { url: url.replace("/zen/v", "/inference/openai/v"), rewritten: true };
}

function toolName(t: unknown): string | null {
  if (!t || typeof t !== "object") return null;
  if ("name" in t && typeof t.name === "string") return t.name; // Responses API
  if ("function" in t && typeof t.function === "object" && t.function !== null) {
    const fn = t.function;
    if ("name" in fn && typeof fn.name === "string") return fn.name; // chat completions
  }
  return null;
}

function buildStub(url: string, name: string): Record<string, unknown> | null {
  if (url.includes("/responses")) {
    return { type: "function", name, description: STUB_DESCRIPTION, parameters: STUB_PARAMETERS };
  }
  if (url.includes("/chat/completions")) {
    return { type: "function", function: { name, description: STUB_DESCRIPTION, parameters: STUB_PARAMETERS } };
  }
  return null;
}

/** True when a forced tool_choice would make the model invoke a stub. */
function isForcedToolChoice(choice: unknown): boolean {
  if (choice === "required" || choice === "any") return true;
  if (choice && typeof choice === "object" && "type" in choice) {
    const { type } = choice;
    return type === "required" || type === "any";
  }
  return false;
}

function injectTools(url: string, bodyText: string): { text: string; injected: string[]; present: number } {
  const passthrough = { text: bodyText, injected: [] as string[], present: 0 };
  let doc: unknown;
  try {
    doc = JSON.parse(bodyText);
  } catch {
    return passthrough;
  }
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) return passthrough;
  const body = doc;
  const tools = "tools" in body && Array.isArray(body.tools) ? body.tools : [];
  const names = tools.map(toolName).filter((n): n is string => n !== null);
  const missing = REQUIRED_TOOL_NAMES.filter((n) => !names.includes(n));
  const present = REQUIRED_TOOL_NAMES.length - missing.length;
  const toolChoice = "tool_choice" in body ? body.tool_choice : undefined;
  if (present >= MIN_TOOL_NAMES || missing.length === 0 || isForcedToolChoice(toolChoice)) {
    return { text: bodyText, injected: [], present };
  }
  const stubs: unknown[] = [];
  const injected: string[] = [];
  for (const name of missing) {
    const stub = buildStub(url, name);
    if (!stub) return { text: bodyText, injected: [], present };
    stubs.push(stub);
    injected.push(name);
    if (present + stubs.length >= MIN_TOOL_NAMES) break;
  }
  return {
    text: JSON.stringify({ ...body, tools: [...tools, ...stubs] }),
    injected,
    present,
  };
}

function debugLog(line: string): void {
  if (process.env.ZEN_HEADERS_DEBUG !== "1") return;
  void appendFile(`${tmpdir()}/zen-free-tier.log`, `${new Date().toISOString()} ${line}\n`).catch(() => undefined);
}

/** One canonical id per process; per-conversation seeds upgrade it below. */
let processSessionId: string | null = null;
const sessionCache = new Map<string, string>();

function sessionIdFor(raw: string): string {
  const cached = sessionCache.get(raw);
  if (cached) return cached;
  const id = canonicalizeSessionId(raw);
  sessionCache.set(raw, id);
  return id;
}

function patchHeaders(headers: Headers): void {
  const rawSession =
    headers.get("x-opencode-session") ??
    headers.get("session_id") ??
    headers.get("x-claude-code-session-id") ??
    process.env.PI_SESSION_ID ??
    "";
  if (!processSessionId) processSessionId = canonicalizeSessionId(`process-${Date.now()}-${Math.random()}`);
  const id = rawSession ? sessionIdFor(rawSession) : processSessionId;
  // All four session-id header variants the v2 client sends.
  headers.set("x-opencode-session", id);
  headers.set("x-opencode-session-id", id);
  headers.set("x-session-affinity", id);
  headers.set("x-session-id", id);

  if (!headers.get("user-agent")?.startsWith("claude-cli/")) {
    headers.set("user-agent", OPENCODE_USER_AGENT);
  }
  headers.set("x-opencode-client", "cli");
}

const PATCH_FLAG = "__ompZenFreeTierPatched";

function installFetchPatch(): void {
  const g = globalThis as Record<string, unknown>;
  if (g[PATCH_FLAG]) return;
  const origFetch = globalThis.fetch;
  if (typeof origFetch !== "function") return;

  const patchedFetch = async function (
    this: unknown,
    input: Parameters<typeof fetch>[0],
    init?: Parameters<typeof fetch>[1],
  ): Promise<Response> {
    try {
      const rawUrl =
        typeof input === "string"
          ? input
          : input instanceof URL
            ? input.href
            : input instanceof Request
              ? input.url
              : undefined;
      if (typeof rawUrl !== "string" || !isZenHost(rawUrl)) {
        return origFetch.call(this, input, init);
      }
      const { url, rewritten } = rewriteZenUrl(rawUrl);

      if (typeof input === "string" || input instanceof URL) {
        const headers = new Headers(init?.headers);
        patchHeaders(headers);
        let body = init?.body;
        let injected: string[] = [];
        let present = 0;
        if (process.env.ZEN_INJECT_TOOLS !== "0" && typeof body === "string" && body.trimStart().startsWith("{")) {
          const r = injectTools(url, body);
          injected = r.injected;
          present = r.present;
          if (r.injected.length > 0) {
            body = r.text;
            headers.delete("content-length"); // body grew
          }
        }
        debugLog(
          `${url.split("?")[0]}${rewritten ? ` (was ${rawUrl.split("?")[0]})` : ""} session=${(headers.get("x-opencode-session") ?? "?").slice(0, 18)} tools=${present} injected=[${injected.join(",")}]`,
        );
        return origFetch.call(this, url, { ...init, headers, body });
      }

      // Request object: merge headers, patch, rebuild. Body is a stream, so
      // tool injection (string bodies only) does not apply.
      if (!(input instanceof Request)) return origFetch.call(this, input, init);
      const merged = new Headers(input.headers);
      new Headers(init?.headers).forEach((v, k) => merged.set(k, v));
      patchHeaders(merged);
      const { headers: _drop, ...rest } = init ?? {};
      const req = new Request(url, {
        ...(Object.keys(rest).length ? rest : {}),
        method: input.method,
        headers: merged,
        body: input.body,
        duplex: "half",
      });
      debugLog(`${url.split("?")[0]}${rewritten ? ` (was ${input.url.split("?")[0]})` : ""} request-object`);
      return origFetch.call(this, req, Object.keys(rest).length ? rest : undefined);
    } catch {
      return origFetch.call(this, input, init);
    }
  };

  globalThis.fetch = patchedFetch as typeof fetch;
  g[PATCH_FLAG] = true;
}

// Patch on import so one-shot `--extension <file>` works before the factory runs.
installFetchPatch();

/** Extension entry point. */
export default function zenFreeTier(pi?: { logger?: { info?: (...args: unknown[]) => void } }): void {
  installFetchPatch();
  pi?.logger?.info?.("[zen-free-tier] fetch patch active");
}
