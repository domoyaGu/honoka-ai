package com.honoka.api.chat;

/**
 * 对话 SSE —— Mock + 第 2 跳真模型流式
 *
 * Mock：/mock-stream、/rag-mock-stream、/agent-mock-stream（对照与无 Key 时演示）  
 * 真模型：/stream、/rag-stream（OpenAI 兼容；Abort → cancelled 停读上游）  
 * 事件体：data: {"type":"meta"|"chunk"|"done"|"error", ...}
 */
import com.honoka.api.agent.AgentOrchestrator;
import com.honoka.api.common.ApiResponse;
import com.honoka.api.llm.OpenAiCompatClient;
import com.honoka.api.rag.Citation;
import com.honoka.api.rag.KeywordRetriever;
import com.honoka.api.rag.RagIndexService;
import com.honoka.api.rag.RagPromptBuilder;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

@RestController
@RequestMapping("/chat")
public class ChatController {

  private final ScheduledExecutorService scheduler =
      Executors.newScheduledThreadPool(
          4,
          r -> {
            Thread t = new Thread(r, "honoka-sse");
            t.setDaemon(true);
            return t;
          });

  private final RagIndexService ragIndexService;
  private final AgentOrchestrator agentOrchestrator;
  private final OpenAiCompatClient llmClient;

  public ChatController(
      RagIndexService ragIndexService,
      AgentOrchestrator agentOrchestrator,
      OpenAiCompatClient llmClient) {
    this.ragIndexService = ragIndexService;
    this.agentOrchestrator = agentOrchestrator;
    this.llmClient = llmClient;
  }

  /** 是否已配置真模型（不返回 Key） */
  @GetMapping("/llm-status")
  public ApiResponse<Map<String, Object>> llmStatus() {
    Map<String, Object> data = new HashMap<>();
    data.put("configured", llmClient.isConfigured());
    data.put("model", llmClient.model());
    return ApiResponse.ok(data);
  }

  @GetMapping("/agent/tools")
  public ApiResponse<List<Map<String, Object>>> agentTools() {
    return ApiResponse.ok(agentOrchestrator.toolCatalog());
  }

  /**
   * HITL：同意/拒绝写工具（stock_paper_tick / reset / toggle）。
   * Body: { "runId", "stepIndex", "decision": "approve"|"reject" }
   */
  @PostMapping("/agent/approve")
  public ApiResponse<Map<String, Object>> agentApprove(@RequestBody Map<String, Object> body) {
    String runId = body.get("runId") == null ? "" : String.valueOf(body.get("runId")).trim();
    String decision =
        body.get("decision") == null ? "" : String.valueOf(body.get("decision")).trim();
    int stepIndex = -1;
    if (body.get("stepIndex") instanceof Number n) {
      stepIndex = n.intValue();
    }
    if (runId.isEmpty() || stepIndex < 0 || decision.isEmpty()) {
      return ApiResponse.fail("需要 runId、stepIndex、decision");
    }
    Map<String, Object> result = agentOrchestrator.resolveApproval(runId, stepIndex, decision);
    if (Boolean.FALSE.equals(result.get("ok"))) {
      return ApiResponse.fail(String.valueOf(result.getOrDefault("error", "审批失败")));
    }
    return ApiResponse.ok(result);
  }

  @PostMapping(
      value = "/mock-stream",
      produces = {MediaType.TEXT_EVENT_STREAM_VALUE, MediaType.APPLICATION_JSON_VALUE})
  public Object mockStream(@RequestBody Map<String, Object> body) {
    String prompt = readPrompt(body);
    if (prompt.isEmpty()) {
      return ResponseEntity.ok(ApiResponse.fail("请输入问题"));
    }
    return streamMockText("prompt: " + prompt, null);
  }

  @PostMapping(
      value = "/rag-mock-stream",
      produces = {MediaType.TEXT_EVENT_STREAM_VALUE, MediaType.APPLICATION_JSON_VALUE})
  public Object ragMockStream(@RequestBody Map<String, Object> body) {
    String prompt = readPrompt(body);
    if (prompt.isEmpty()) {
      return ResponseEntity.ok(ApiResponse.fail("请输入问题"));
    }
    ensureIndex();
    List<KeywordRetriever.ScoredChunk> hits = ragIndexService.retrieve(prompt, readTopK(body));
    String assembled = RagPromptBuilder.buildPrompt(prompt, hits);
    String answer = RagPromptBuilder.buildMockAnswer(prompt, hits);
    List<Citation> citations = RagPromptBuilder.toCitations(hits);
    return streamMockText(answer, citations, assembled.length(), null);
  }

  @PostMapping(
      value = "/agent-mock-stream",
      produces = {MediaType.TEXT_EVENT_STREAM_VALUE, MediaType.APPLICATION_JSON_VALUE})
  public Object agentMockStream(@RequestBody Map<String, Object> body) {
    String prompt = readPrompt(body);
    if (prompt.isEmpty()) {
      return ResponseEntity.ok(ApiResponse.fail("请输入问题"));
    }
    ensureIndex();
    AgentOrchestrator.AgentRun run = agentOrchestrator.planAndRun(prompt, readTopK(body));
    return streamMockText(run.answer(), run.citations(), -1, run.steps(), run.runId());
  }

  /**
   * 真模型纯对话流式（无检索）。Body: { "prompt": "..." }
   */
  @PostMapping(
      value = "/stream",
      produces = {MediaType.TEXT_EVENT_STREAM_VALUE, MediaType.APPLICATION_JSON_VALUE})
  public Object realStream(@RequestBody Map<String, Object> body) {
    String prompt = readPrompt(body);
    if (prompt.isEmpty()) {
      return ResponseEntity.ok(ApiResponse.fail("请输入问题"));
    }
    if (!llmClient.isConfigured()) {
      return ResponseEntity.ok(ApiResponse.fail("未配置 OPENAI_API_KEY，请先在仓库根 .env 填写"));
    }
    List<OpenAiCompatClient.ChatMessage> messages =
        List.of(
            new OpenAiCompatClient.ChatMessage(
                "system", "你是 Honoka 助手。回答简洁、准确；不确定时说明不确定。"),
            new OpenAiCompatClient.ChatMessage("user", prompt));
    return streamLlm(messages, null, -1);
  }

  /**
   * 真模型 RAG 流式：检索 → Prompt → LLM SSE。Body: { "prompt": "...", "topK": 4 }
   */
  @PostMapping(
      value = "/rag-stream",
      produces = {MediaType.TEXT_EVENT_STREAM_VALUE, MediaType.APPLICATION_JSON_VALUE})
  public Object ragRealStream(@RequestBody Map<String, Object> body) {
    String prompt = readPrompt(body);
    if (prompt.isEmpty()) {
      return ResponseEntity.ok(ApiResponse.fail("请输入问题"));
    }
    if (!llmClient.isConfigured()) {
      return ResponseEntity.ok(ApiResponse.fail("未配置 OPENAI_API_KEY，请先在仓库根 .env 填写"));
    }
    ensureIndex();
    List<KeywordRetriever.ScoredChunk> hits = ragIndexService.retrieve(prompt, readTopK(body));
    String assembled = RagPromptBuilder.buildPrompt(prompt, hits);
    List<Citation> citations = RagPromptBuilder.toCitations(hits);
    // 整段 assembled 作为 user 内容：系统约束已在 buildPrompt 开头
    List<OpenAiCompatClient.ChatMessage> messages =
        List.of(new OpenAiCompatClient.ChatMessage("user", assembled));
    return streamLlm(messages, citations, assembled.length());
  }

  private SseEmitter streamLlm(
      List<OpenAiCompatClient.ChatMessage> messages, List<Citation> citations, int promptChars) {
    SseEmitter emitter = new SseEmitter(0L);
    AtomicBoolean cancelled = new AtomicBoolean(false);
    StringBuilder full = new StringBuilder();

    Runnable stop = () -> cancelled.set(true);
    emitter.onCompletion(stop);
    emitter.onTimeout(stop);
    emitter.onError(e -> stop.run());

    scheduler.execute(
        () -> {
          try {
            if (citations != null) {
              Map<String, Object> meta = new HashMap<>();
              meta.put("type", "meta");
              meta.put("citations", citations);
              if (promptChars >= 0) {
                meta.put("promptChars", promptChars);
              }
              meta.put("model", llmClient.model());
              emitter.send(SseEmitter.event().data(meta, MediaType.APPLICATION_JSON));
            }

            llmClient.streamChat(
                messages,
                delta -> {
                  if (cancelled.get()) {
                    return;
                  }
                  full.append(delta);
                  try {
                    emitter.send(
                        SseEmitter.event()
                            .data(
                                Map.of("type", "chunk", "text", delta), MediaType.APPLICATION_JSON));
                  } catch (IOException ex) {
                    cancelled.set(true);
                  }
                },
                () -> {
                  if (cancelled.get()) {
                    return;
                  }
                  try {
                    Map<String, Object> done = new HashMap<>();
                    done.put("type", "done");
                    done.put("text", full.toString());
                    if (citations != null) {
                      done.put("citations", citations);
                    }
                    done.put("model", llmClient.model());
                    emitter.send(SseEmitter.event().data(done, MediaType.APPLICATION_JSON));
                    emitter.complete();
                  } catch (IOException ex) {
                    emitter.completeWithError(ex);
                  }
                },
                err -> {
                  if (cancelled.get()) {
                    return;
                  }
                  try {
                    Map<String, Object> payload = new HashMap<>();
                    payload.put("type", "error");
                    payload.put(
                        "message", err.getMessage() == null ? "LLM 调用失败" : err.getMessage());
                    emitter.send(SseEmitter.event().data(payload, MediaType.APPLICATION_JSON));
                    emitter.complete();
                  } catch (IOException ex) {
                    emitter.completeWithError(ex);
                  }
                },
                cancelled);
          } catch (Exception ex) {
            emitter.completeWithError(ex);
          }
        });

    return emitter;
  }

  private SseEmitter streamMockText(String full, List<Citation> citations) {
    return streamMockText(full, citations, -1, null, null);
  }

  private SseEmitter streamMockText(
      String full, List<Citation> citations, int promptChars, List<Map<String, Object>> toolSteps) {
    return streamMockText(full, citations, promptChars, toolSteps, null);
  }

  private SseEmitter streamMockText(
      String full,
      List<Citation> citations,
      int promptChars,
      List<Map<String, Object>> toolSteps,
      String runId) {
    SseEmitter emitter = new SseEmitter(0L);
    AtomicInteger index = new AtomicInteger(0);
    ScheduledFuture<?>[] futureHolder = new ScheduledFuture<?>[1];
    int startPhase = (toolSteps != null && !toolSteps.isEmpty()) ? 0 : (citations != null ? 1 : 2);
    AtomicInteger phase = new AtomicInteger(startPhase);
    AtomicInteger toolIndex = new AtomicInteger(0);

    futureHolder[0] =
        scheduler.scheduleAtFixedRate(
            () -> {
              try {
                if (phase.get() == 0) {
                  int ti = toolIndex.getAndIncrement();
                  if (ti < toolSteps.size()) {
                    Map<String, Object> payload = new HashMap<>();
                    payload.put("type", "tool");
                    payload.put("step", toolSteps.get(ti));
                    if (runId != null) {
                      payload.put("runId", runId);
                    }
                    emitter.send(SseEmitter.event().data(payload, MediaType.APPLICATION_JSON));
                    return;
                  }
                  phase.set(citations != null ? 1 : 2);
                  return;
                }
                if (phase.get() == 1) {
                  Map<String, Object> meta = new HashMap<>();
                  meta.put("type", "meta");
                  meta.put("citations", citations);
                  if (promptChars >= 0) {
                    meta.put("promptChars", promptChars);
                  }
                  if (runId != null) {
                    meta.put("runId", runId);
                  }
                  emitter.send(SseEmitter.event().data(meta, MediaType.APPLICATION_JSON));
                  phase.set(2);
                  return;
                }
                int i = index.getAndIncrement();
                if (i < full.length()) {
                  String piece = String.valueOf(full.charAt(i));
                  emitter.send(
                      SseEmitter.event()
                          .data(Map.of("type", "chunk", "text", piece), MediaType.APPLICATION_JSON));
                  return;
                }
                if (futureHolder[0] != null) {
                  futureHolder[0].cancel(false);
                }
                Map<String, Object> done = new HashMap<>();
                done.put("type", "done");
                done.put("text", full);
                if (citations != null) {
                  done.put("citations", citations);
                }
                if (toolSteps != null) {
                  done.put("steps", toolSteps);
                }
                if (runId != null) {
                  done.put("runId", runId);
                }
                emitter.send(SseEmitter.event().data(done, MediaType.APPLICATION_JSON));
                emitter.complete();
              } catch (IOException ex) {
                if (futureHolder[0] != null) {
                  futureHolder[0].cancel(false);
                }
                emitter.completeWithError(ex);
              }
            },
            0,
            50,
            TimeUnit.MILLISECONDS);

    Runnable stop =
        () -> {
          if (futureHolder[0] != null) {
            futureHolder[0].cancel(false);
          }
        };
    emitter.onCompletion(stop);
    emitter.onTimeout(stop);
    emitter.onError(e -> stop.run());

    return emitter;
  }

  private void ensureIndex() {
    if (ragIndexService.size() == 0) {
      try {
        ragIndexService.rebuild();
      } catch (Exception ignored) {
        // 空库话术由 Prompt / Mock 处理；Embedding 失败不挡 Mock
      }
    }
  }

  private static String readPrompt(Map<String, Object> body) {
    return body.get("prompt") == null ? "" : String.valueOf(body.get("prompt")).trim();
  }

  private static Integer readTopK(Map<String, Object> body) {
    if (body.get("topK") instanceof Number n) {
      return n.intValue();
    }
    return null;
  }
}
