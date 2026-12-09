<script setup lang="ts">
/**
 * AI 对话页 —— 第 2 跳真模型 + Mock 对照 + 第 3 跳 Agent HITL
 *
 * 数据流：输入 → AbortController → streamMockReply
 *   → tool / meta.citations → onChunk 追加 → 停止 abort
 *   → pending_approval 写工具 → approveAgentStep → 更新轨迹
 */
import { computed, nextTick, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import {
  approveAgentStep,
  fetchLlmStatus,
  streamMockReply,
  type AgentToolStep,
  type Citation,
  type StreamMode,
} from "@/composables/useMockChatStream";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  toolSteps?: AgentToolStep[];
  agentRunId?: string;
}

const input = ref("");
const streaming = ref(false);
/** 默认真 RAG；无 Key 时后端会提示去配 .env */
const mode = ref<StreamMode>("rag");
const llmConfigured = ref(false);
const llmModel = ref("");
const messages = ref<ChatMessage[]>([]);
const listRef = ref<HTMLElement | null>(null);
const approvingKey = ref("");
let abort: AbortController | null = null;

onMounted(async () => {
  try {
    const st = await fetchLlmStatus();
    llmConfigured.value = st.configured;
    llmModel.value = st.model;
  } catch {
    llmConfigured.value = false;
  }
});

function scrollBottom() {
  void nextTick(() => {
    const el = listRef.value;
    if (el) el.scrollTop = el.scrollHeight;
  });
}

function newId() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

async function onSend() {
  const prompt = input.value.trim();
  if (!prompt || streaming.value) return;

  messages.value.push({ id: newId(), role: "user", content: prompt });
  input.value = "";

  // 先放空助手气泡；后续必须改 messages 里的响应式项
  // （勿改 push 前的裸对象，否则 Vue 不刷新，看起来像「一次性全出来」）
  messages.value.push({
    id: newId(),
    role: "assistant",
    content: "",
    citations: [],
    toolSteps: [],
  });
  const assistantIdx = messages.value.length - 1;
  scrollBottom();

  abort = new AbortController();
  streaming.value = true;

  try {
    await streamMockReply(
      prompt,
      {
        signal: abort.signal,
        onChunk: (piece) => {
          const msg = messages.value[assistantIdx];
          if (!msg) return;
          msg.content += piece;
          scrollBottom();
        },
        onCitations: (citations) => {
          const msg = messages.value[assistantIdx];
          if (!msg) return;
          msg.citations = citations;
          scrollBottom();
        },
        onToolStep: (step) => {
          const msg = messages.value[assistantIdx];
          if (!msg) return;
          if (step.runId) msg.agentRunId = step.runId;
          const list = msg.toolSteps ? [...msg.toolSteps] : [];
          const idx =
            typeof step.stepIndex === "number"
              ? list.findIndex((s) => s.stepIndex === step.stepIndex && s.runId === step.runId)
              : list.findIndex(
                  (s) =>
                    s.tool === step.tool &&
                    JSON.stringify(s.args) === JSON.stringify(step.args),
                );
          if (idx >= 0) {
            list[idx] = { ...list[idx], ...step };
          } else {
            list.push(step);
          }
          msg.toolSteps = list;
          scrollBottom();
        },
      },
      mode.value,
    );
  } catch (e) {
    const msg = messages.value[assistantIdx];
    // 用户点停止会 abort，不算错误提示
    if (e instanceof DOMException && e.name === "AbortError") {
      if (msg && !msg.content) {
        msg.content = "（已停止）";
      }
      return;
    }
    const errText = e instanceof Error ? e.message : "流式请求失败";
    ElMessage.error(errText);
    if (msg && !msg.content) {
      msg.content = `错误：${errText}`;
    }
  } finally {
    streaming.value = false;
    abort = null;
  }
}

function onStop() {
  abort?.abort();
}

function stepKey(msgId: string, step: AgentToolStep) {
  return `${msgId}:${step.runId || ""}:${step.stepIndex ?? step.tool}`;
}

async function onApprove(msg: ChatMessage, step: AgentToolStep, decision: "approve" | "reject") {
  const runId = step.runId || msg.agentRunId;
  if (!runId || typeof step.stepIndex !== "number") {
    ElMessage.error("缺少 runId/stepIndex，无法审批");
    return;
  }
  const key = stepKey(msg.id, step);
  if (approvingKey.value) return;
  approvingKey.value = key;
  try {
    const data = await approveAgentStep({
      runId,
      stepIndex: step.stepIndex,
      decision,
    });
    if (data.steps?.length) {
      msg.toolSteps = data.steps;
    } else if (data.step && msg.toolSteps) {
      const list = [...msg.toolSteps];
      const i = list.findIndex((s) => s.stepIndex === data.step?.stepIndex);
      if (i >= 0) list[i] = data.step;
      msg.toolSteps = list;
    }
    if (data.answer) {
      msg.content = `${msg.content}\n\n——\n${data.answer}`;
    }
    ElMessage.success(decision === "approve" ? "已同意执行" : "已拒绝");
    scrollBottom();
  } catch (e) {
    ElMessage.error(e instanceof Error ? e.message : "审批失败");
  } finally {
    approvingKey.value = "";
  }
}

const modeLabel = computed(() => {
  switch (mode.value) {
    case "rag":
      return "真·RAG";
    case "chat":
      return "真·对话";
    case "rag-mock":
      return "RAG Mock";
    case "agent":
      return "Agent Mock";
    default:
      return "纯 Mock";
  }
});
</script>

<template>
  <el-card shadow="never" class="chat-card">
    <template #header>
      <div class="head">
        <span>AI 对话 · {{ modeLabel }}</span>
        <el-tag size="small" type="success">SSE</el-tag>
        <el-tag size="small" :type="llmConfigured ? 'success' : 'info'">
          {{ llmConfigured ? `LLM · ${llmModel || "ok"}` : "未配 Key · 可用 Mock" }}
        </el-tag>
        <el-radio-group v-model="mode" size="small" :disabled="streaming">
          <el-radio-button value="rag">真·RAG</el-radio-button>
          <el-radio-button value="chat">真·对话</el-radio-button>
          <el-radio-button value="rag-mock">RAG Mock</el-radio-button>
          <el-radio-button value="agent">Agent</el-radio-button>
          <el-radio-button value="mock">Mock</el-radio-button>
        </el-radio-group>
      </div>
    </template>

    <div ref="listRef" class="msg-list">
      <div
        v-for="m in messages"
        :key="m.id"
        class="msg"
        :class="m.role"
      >
        <div class="role">{{ m.role === "user" ? "我" : "助手" }}</div>
        <div class="bubble-wrap">
          <div
            v-if="m.role === 'assistant' && m.toolSteps?.length"
            class="tool-steps"
          >
            <div class="citations-title">工具调用</div>
            <div
              v-for="(s, si) in m.toolSteps"
              :key="`${s.tool}-${s.stepIndex ?? si}`"
              class="tool-step"
              :class="{ pending: s.status === 'pending_approval' }"
            >
              <div class="tool-head">
                <code>{{ s.tool }}</code>
                <el-tag
                  v-if="s.status"
                  size="small"
                  :type="
                    s.status === 'pending_approval'
                      ? 'warning'
                      : s.status === 'rejected'
                        ? 'info'
                        : s.status === 'executed'
                          ? 'success'
                          : 'primary'
                  "
                >
                  {{ s.status }}
                </el-tag>
              </div>
              <span class="tool-args">{{ JSON.stringify(s.args) }}</span>
              <p v-if="s.preview" class="tool-preview">{{ s.preview }}</p>
              <div
                v-if="s.status === 'pending_approval'"
                class="tool-approve"
              >
                <el-button
                  type="primary"
                  size="small"
                  :loading="approvingKey === stepKey(m.id, s)"
                  :disabled="!!approvingKey && approvingKey !== stepKey(m.id, s)"
                  @click="onApprove(m, s, 'approve')"
                >
                  同意执行
                </el-button>
                <el-button
                  size="small"
                  :disabled="!!approvingKey"
                  @click="onApprove(m, s, 'reject')"
                >
                  拒绝
                </el-button>
              </div>
            </div>
          </div>
          <div class="bubble">{{ m.content || "…" }}</div>
          <div
            v-if="m.role === 'assistant' && m.citations?.length"
            class="citations"
          >
            <div class="citations-title">引用片段</div>
            <div
              v-for="(c, idx) in m.citations"
              :key="c.chunkId"
              class="citation"
            >
              <span class="cite-idx">[{{ idx + 1 }}]</span>
              <span class="cite-doc">{{ c.docName }}</span>
              <span class="cite-src">{{ c.source }}</span>
              <p class="cite-snip">{{ c.snippet }}</p>
            </div>
          </div>
        </div>
      </div>
      <el-empty
        v-if="!messages.length"
        description="默认走 RAG：检索 samples/uploads 后流式回答并展示引用；可切回纯 Mock"
      />
    </div>

    <div class="composer">
      <el-input
        v-model="input"
        type="textarea"
        :rows="3"
        placeholder="Agent 可试：今天模拟盘能不能开仓？同意的话帮我 tick 一笔"
        :disabled="streaming"
        @keydown.enter.exact.prevent="onSend"
      />
      <div class="actions">
        <el-button v-if="streaming" type="warning" @click="onStop">停止</el-button>
        <el-button type="primary" :loading="streaming" @click="onSend">
          发送
        </el-button>
      </div>
    </div>
  </el-card>
</template>

<style scoped lang="scss">
.chat-card {
  display: flex;
  flex-direction: column;
  min-height: calc(100vh - 160px);

  :deep(.el-card__body) {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
}

.head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.msg-list {
  flex: 1;
  overflow: auto;
  padding: 8px;
  background: #fafafa;
  border-radius: 8px;
  min-height: 280px;
}

.msg {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;

  &.user {
    flex-direction: row-reverse;

    .bubble {
      background: #2563eb;
      color: #fff;
    }
  }

  &.assistant .bubble {
    background: #fff;
    border: 1px solid #e5e7eb;
  }
}

.role {
  font-size: 12px;
  color: #6b7280;
  width: 32px;
  flex-shrink: 0;
  padding-top: 8px;
}

.bubble-wrap {
  max-width: 70%;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.bubble {
  padding: 10px 12px;
  border-radius: 10px;
  white-space: pre-wrap;
  line-height: 1.5;
  font-size: 14px;
}

.tool-steps {
  padding: 8px 10px;
  background: #eef2ff;
  border-radius: 8px;
  border: 1px solid #c7d2fe;
  font-size: 12px;
  color: #3730a3;
}

.tool-step {
  margin-bottom: 8px;

  code {
    font-weight: 600;
    margin-right: 6px;
  }

  &.pending {
    padding: 8px;
    border: 1px dashed #f59e0b;
    border-radius: 6px;
    background: #fffbeb;
  }
}

.tool-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 2px;
}

.tool-preview {
  margin: 4px 0;
  color: #92400e;
}

.tool-approve {
  display: flex;
  gap: 8px;
  margin-top: 6px;
}

.tool-args {
  color: #6366f1;
  word-break: break-all;
}

.citations {
  padding: 8px 10px;
  background: #f3f4f6;
  border-radius: 8px;
  border: 1px dashed #d1d5db;
  font-size: 12px;
  color: #374151;
}

.citations-title {
  font-weight: 600;
  margin-bottom: 6px;
  color: #4b5563;
}

.citation {
  margin-bottom: 8px;

  &:last-child {
    margin-bottom: 0;
  }
}

.cite-idx {
  color: #2563eb;
  margin-right: 4px;
}

.cite-doc {
  font-weight: 500;
  margin-right: 6px;
}

.cite-src {
  color: #9ca3af;
}

.cite-snip {
  margin: 4px 0 0;
  line-height: 1.4;
  color: #6b7280;
  white-space: pre-wrap;
}

.composer {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
