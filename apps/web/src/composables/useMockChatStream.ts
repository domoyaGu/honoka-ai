/**
 * 消费后端 SSE（Mock / 真模型）
 *
 * 事件：`data: {"type":"tool"|"meta"|"chunk"|"done"|"error", ...}\n\n`
 * 真模型：`/chat/stream`、`/chat/rag-stream`（第 2 跳）
 */
import { getToken } from "@/composables/auth";

export interface Citation {
  chunkId: string;
  docId: string;
  docName: string;
  source: string;
  snippet: string;
  score: number;
}

export interface AgentToolStep {
  tool: string;
  args?: unknown;
  result?: unknown;
  /** ok | pending_approval | executed | rejected */
  status?: string;
  preview?: string;
  runId?: string;
  stepIndex?: number;
}

export interface StreamHandlers {
  onChunk: (text: string) => void;
  onCitations?: (citations: Citation[]) => void;
  onToolStep?: (step: AgentToolStep) => void;
  onDone?: (full: string) => void;
  signal?: AbortSignal;
}

interface SsePayload {
  type: "tool" | "meta" | "chunk" | "done" | "error";
  text?: string;
  message?: string;
  citations?: Citation[];
  promptChars?: number;
  step?: AgentToolStep;
  steps?: AgentToolStep[];
  runId?: string;
  model?: string;
}

/** rag / chat = 真模型；*-mock / agent = Mock */
export type StreamMode = "rag" | "chat" | "rag-mock" | "mock" | "agent";

export async function streamMockReply(
  prompt: string,
  handlers: StreamHandlers,
  mode: StreamMode = "rag",
): Promise<string> {
  const path =
    mode === "agent"
      ? "/api/chat/agent-mock-stream"
      : mode === "rag"
        ? "/api/chat/rag-stream"
        : mode === "chat"
          ? "/api/chat/stream"
          : mode === "rag-mock"
            ? "/api/chat/rag-mock-stream"
            : "/api/chat/mock-stream";
  const res = await fetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}),
    },
    body: JSON.stringify({ prompt }),
    signal: handlers.signal,
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  if (!res.body) {
    throw new Error("响应无 body，无法流式读取");
  }

  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    const json = (await res.json()) as { code?: number; message?: string };
    throw new Error(json.message || "请求失败");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let full = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";

    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;

      const raw = line.slice(5).trim();
      if (!raw || raw === "[DONE]") continue;

      let payload: SsePayload;
      try {
        payload = JSON.parse(raw) as SsePayload;
      } catch {
        continue;
      }

      if (payload.type === "error") {
        throw new Error(payload.message || "模型流式错误");
      }
      if (payload.type === "tool" && payload.step) {
        handlers.onToolStep?.(payload.step);
      } else if (payload.type === "meta" && payload.citations) {
        handlers.onCitations?.(payload.citations);
      } else if (payload.type === "chunk" && payload.text) {
        full += payload.text;
        handlers.onChunk(payload.text);
      } else if (payload.type === "done") {
        const finalText = payload.text || full;
        full = finalText;
        if (payload.citations) {
          handlers.onCitations?.(payload.citations);
        }
        if (payload.steps) {
          for (const s of payload.steps) {
            handlers.onToolStep?.(s);
          }
        }
        handlers.onDone?.(finalText);
        return finalText;
      }
    }
  }

  return full;
}

/** 查询后端是否已配置 OPENAI_API_KEY（不暴露密钥） */
export async function fetchLlmStatus(): Promise<{ configured: boolean; model: string }> {
  const res = await fetch("/api/chat/llm-status", {
    headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {},
  });
  if (!res.ok) {
    return { configured: false, model: "" };
  }
  const json = (await res.json()) as {
    code?: number;
    data?: { configured?: boolean; model?: string };
  };
  return {
    configured: Boolean(json.data?.configured),
    model: json.data?.model || "",
  };
}

/** HITL：同意/拒绝 Agent 写工具 */
export async function approveAgentStep(input: {
  runId: string;
  stepIndex: number;
  decision: "approve" | "reject";
}): Promise<{
  answer?: string;
  step?: AgentToolStep;
  steps?: AgentToolStep[];
}> {
  const res = await fetch("/api/chat/agent/approve", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}),
    },
    body: JSON.stringify(input),
  });
  const json = (await res.json()) as {
    code?: number;
    message?: string;
    data?: {
      answer?: string;
      step?: AgentToolStep;
      steps?: AgentToolStep[];
    };
  };
  if (!res.ok || (json.code != null && json.code !== 200)) {
    throw new Error(json.message || `审批失败 HTTP ${res.status}`);
  }
  return json.data || {};
}
