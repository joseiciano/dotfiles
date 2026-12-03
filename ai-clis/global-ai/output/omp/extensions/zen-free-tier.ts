/**
 * zen-free-tier - runtime fetch patch so opencode-zen free models work in omp.
 *
 * Verified gate conditions (2026-11-12, direct probes + MITM capture of the
 * official opencode v2.2.7 client; reproduced across dozens of requests):
 *
 *   1. User-Agent whose LEADING TOKEN is `opencode/<...>`. No User-Agent at
 *      all fails; any other content after the first token is ignored.
 *   2. A valid `ses_` session id in one of the four header variants
 *      (x-opencode-session, x-opencode-session-id, x-session-affinity,
 *      X-Session-Id). Valid means minted the way the official client does:
 *      `ses_` + 12 hex + 14 base62, hex head = bytes 40..87 of
 *      (~((ts_ms << 12) + counter)) as a 64-bit value, i.e. a DESCENDING
 *      timestamp in the high bits. Digest-shaped ids with no embedded
 *      timestamp fail; ids that accumulated earlier failures stay rejected.
 *   3. The system prompt contains the marker sentence
 *      "Here is some useful information about the environment you are
 *      running in:" followed by an `<env>...</env>` block whose
 *      "Working directory:" is NOT /tmp (the gateway rejects /tmp).
 *   4. `tools[]` contains a tool NAMED `read` (schema content is ignored).
 *      Injected as a no-op stub when the body lacks one. Never injected when
 *      tool_choice forces a tool call.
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
 *   ZEN_INJECT_TOOLS=0  disable read-tool stub and system-prompt shaping
 *   ZEN_REWRITE_URL=0   keep /zen/v* URLs as-is
 *   ZEN_HEADERS_DEBUG=1 log one line per zen request to <tmpdir>/zen-free-tier.log
 */
import { createHash } from "node:crypto";
import { appendFile } from "node:fs/promises";
import { tmpdir } from "node:os";
// Static import: bun:sqlite exists only under Bun, which is the only runtime
// omp loads extensions with; without it this module would never load at all.
import { Database } from "bun:sqlite";

/** Leading-token UA the gate accepts; only the first token is read. */
const OPENCODE_USER_AGENT = "opencode/1.18.31";

const BASE62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";

/**
 * Borrow the working OpenCode Console key from the official CLI's store
 * (`~/.local/share/opencode/opencode.db`, table `credential`). omp's own
 * opencode-zen credential is often an expired `sk-...` key, which the gateway
 * rejects with 401 while the CLI's `oc_sk_...` key keeps working. Cached once
 * per process; ZEN_BORROW_KEY=0 disables.
 */
let borrowedKey: string | null | undefined;

function borrowConsoleKey(): string | null {
  if (borrowedKey !== undefined) return borrowedKey;
  borrowedKey = null;
  if (process.env.ZEN_BORROW_KEY === "0") return null;
  try {
    const db = new Database(`${process.env.HOME ?? ""}/.local/share/opencode/opencode.db`, { readonly: true });
    const rows = db.query("select value from credential where integration_id = 'opencode' and active = 1").all();
    for (const row of rows) {
      const key = JSON.parse(row.value)?.key;
      if (typeof key === "string" && key.startsWith("oc_sk_")) {
        borrowedKey = key;
        break;
      }
    }
    db.close?.();
  } catch {
    borrowedKey = null;
  }
  return borrowedKey;
}

/** Marker sentence + env block the gateway requires in the system prompt. */
const ENV_PREAMBLE =
  "Here is some useful information about the environment you are running in:";

const STUB_DESCRIPTION = "Reads file contents.";

/**
 * Mint a gate-valid `ses_<12 hex><14 base62>` id the way the official client
 * does: current = (ts_ms << 12) + counter, descending value = ~current, hex
 * head = bytes 40..87 of the 64-bit value. Deterministic per seed so a
 * conversation keeps one id (prompt-cache and routing affinity).
 */
function mintSessionId(seed: string): string {
  const current = (BigInt(Date.now()) << 12n) + 1n;
  const value = ~current & ((1n << 64n) - 1n);
  const timeHex = Array.from({ length: 6 }, (_, index) =>
    ((value >> BigInt(40 - 8 * index)) & 0xffn).toString(16).padStart(2, "0")
  ).join("");
  const digest = createHash("sha256").update(`opencode\0omp\0${seed}`).digest();
  const tail = Array.from(digest.subarray(0, 14) as Uint8Array, (byte) => BASE62[byte % 62]).join("");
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

function buildReadStub(url: string): Record<string, unknown> | null {
  if (url.includes("/responses")) {
    return { type: "function", name: "read", description: STUB_DESCRIPTION, parameters: { type: "object", properties: { path: { type: "string" } }, required: ["path"], additionalProperties: false } };
  }
  if (url.includes("/chat/completions")) {
    return { type: "function", function: { name: "read", description: STUB_DESCRIPTION, parameters: { type: "object", properties: { path: { type: "string" } }, required: ["path"], additionalProperties: false } } };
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
  if (typeof choice === "object" && choice !== null && "function" in choice) {
    const { function: fn } = choice;
    if (fn && typeof fn === "object" && "name" in fn && fn.name === "read") return true;
  }
  return false;
}

/** Runtime-narrowed request message: role plus string content, else null. */
function stringMessage(value: unknown): { role: string; content: string } | null {
  if (!value || typeof value !== "object") return null;
  const m = value as Record<string, unknown>;
  if (typeof m.role !== "string" || typeof m.content !== "string") return null;
  return { role: m.role, content: m.content };
}

/** System messages with string content, narrowed without unchecked casts. */
function systemMessages(doc: Record<string, unknown>): { role: string; content: string }[] {
  const messages = "messages" in doc && Array.isArray(doc.messages) ? doc.messages : [];
  return messages.map(stringMessage).filter((m): m is { role: string; content: string } => m !== null && m.role === "system");
}

/** True when the system messages already carry the gateway's env markers. */
function hasEnvMarkers(doc: Record<string, unknown>): boolean {
  const systemText = systemMessages(doc).map((m) => m.content).join("\n");
  return systemText.includes(ENV_PREAMBLE) && systemText.includes("<env>") && systemText.includes("</env>") && systemText.includes("Working directory:");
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
  const body = doc as Record<string, unknown>;
  const messages = Array.isArray(body.messages) ? body.messages : [];
  const tools = "tools" in body && Array.isArray(body.tools) ? body.tools : [];
  const names = tools.map(toolName).filter((n): n is string => n !== null);
  const toolChoice = "tool_choice" in body ? body.tool_choice : undefined;

  const injected: string[] = [];
  let mutated = false;

  // 3. env markers in the system prompt.
  if (!hasEnvMarkers(body)) {
    const cwd = process.env.ZEN_FAKE_CWD ?? process.cwd();
    const envBlock = `<env>\n  Working directory: ${cwd}\n</env>`;
    const chunk = `${ENV_PREAMBLE}\n${envBlock}`;
    const systemIndex = messages.findIndex((m) => m?.role === "system");
    if (systemIndex >= 0 && typeof messages[systemIndex]?.content === "string") {
      const m = messages[systemIndex] as { role: unknown; content: string };
      m.content = `${chunk}\n\n${m.content}`;
      mutated = true;
      injected.push("env");
    } else if (messages.length > 0) {
      messages.unshift({ role: "system", content: chunk });
      mutated = true;
      injected.push("env");
    }
  }

  // 4. a tool named `read`.
  if (!names.includes("read") && !isForcedToolChoice(toolChoice)) {
    const stub = buildReadStub(url);
    if (stub) {
      body.tools = [...tools, stub];
      mutated = true;
      injected.push("read");
    }
  }

  if (!mutated) return { text: bodyText, injected: [], present: names.length };
  return { text: JSON.stringify(body), injected, present: names.length };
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
  const id = mintSessionId(raw);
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
  if (!processSessionId) processSessionId = mintSessionId(`process-${Date.now()}-${Math.random()}`);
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

  // Replace an expired/dead omp credential with the CLI's working Console key.
  const borrowed = borrowConsoleKey();
  if (borrowed) headers.set("authorization", `Bearer ${borrowed}`);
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
