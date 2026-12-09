package com.honoka.api.agent;

/**
 * Agent 编排（第 3 跳）：白名单工具 + Mock 规划 + 写操作 HITL。
 *
 * RAG 链：rag_stats → search_docs（原 Mock）。  
 * 股票链：stock_market → stock_paper → stock_signals → 写工具 pending_approval。  
 * 真模型阶段把「选工具」交给 LLM Function Calling，执行层仍走本白名单。
 */
import com.honoka.api.rag.Citation;
import com.honoka.api.rag.KeywordRetriever;
import com.honoka.api.rag.RagIndexService;
import com.honoka.api.rag.RagPromptBuilder;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.stereotype.Service;

@Service
public class AgentOrchestrator {

  public static final String TOOL_SEARCH = "search_docs";
  public static final String TOOL_STATS = "rag_stats";
  public static final String TOOL_STOCK_MARKET = "stock_market";
  public static final String TOOL_STOCK_SIGNALS = "stock_signals";
  public static final String TOOL_STOCK_PAPER = "stock_paper";
  public static final String TOOL_STOCK_TICK = "stock_paper_tick";
  public static final String TOOL_STOCK_RESET = "stock_paper_reset";
  public static final String TOOL_STOCK_TOGGLE = "stock_paper_toggle";

  public static final String STATUS_OK = "ok";
  public static final String STATUS_PENDING = "pending_approval";
  public static final String STATUS_EXECUTED = "executed";
  public static final String STATUS_REJECTED = "rejected";

  private static final int MAX_STEPS = 5;

  private final RagIndexService ragIndexService;
  private final StockSignalClient stockSignalClient;
  private final ConcurrentHashMap<String, PendingRun> pendingRuns = new ConcurrentHashMap<>();

  public AgentOrchestrator(RagIndexService ragIndexService, StockSignalClient stockSignalClient) {
    this.ragIndexService = ragIndexService;
    this.stockSignalClient = stockSignalClient;
  }

  /** 白名单工具说明（给前端 / 文档 / 未来函数调用 schema） */
  public List<Map<String, Object>> toolCatalog() {
    List<Map<String, Object>> tools = new ArrayList<>();
    tools.add(
        Map.of(
            "name", TOOL_SEARCH,
            "description", "在知识库切片中检索与问题相关的文档片段",
            "parameters", Map.of("query", "string", "topK", "number?"),
            "risk", "read"));
    tools.add(
        Map.of(
            "name", TOOL_STATS,
            "description", "查看当前 RAG 索引切片数量与默认检索模式",
            "parameters", Map.of(),
            "risk", "read"));
    tools.add(
        Map.of(
            "name", TOOL_STOCK_MARKET,
            "description", "查询 A 股大盘环境与建仓窗（扁平 v5b）",
            "parameters", Map.of(),
            "risk", "read"));
    tools.add(
        Map.of(
            "name", TOOL_STOCK_SIGNALS,
            "description", "查询自选股买点与可开仓摘要",
            "parameters", Map.of(),
            "risk", "read"));
    tools.add(
        Map.of(
            "name", TOOL_STOCK_PAPER,
            "description", "查询模拟盘现金、持仓与权益",
            "parameters", Map.of(),
            "risk", "read"));
    tools.add(
        Map.of(
            "name", TOOL_STOCK_TICK,
            "description", "按扁平 v5b 规则执行一笔模拟盘日终 tick（买卖）；需人工确认",
            "parameters", Map.of(),
            "risk", "write"));
    tools.add(
        Map.of(
            "name", TOOL_STOCK_RESET,
            "description", "重置模拟盘状态；需人工确认",
            "parameters", Map.of(),
            "risk", "write"));
    tools.add(
        Map.of(
            "name", TOOL_STOCK_TOGGLE,
            "description", "开关模拟盘自动交易；需人工确认",
            "parameters", Map.of("enabled", "boolean?"),
            "risk", "write"));
    return tools;
  }

  public AgentRun planAndRun(String userGoal, Integer topK) {
    String goal = userGoal == null ? "" : userGoal.trim();
    if (isStockIntent(goal)) {
      return planStock(goal);
    }
    return planRag(goal, topK);
  }

  /** HITL：同意或拒绝写工具；返回更新后的步骤与答复摘要。 */
  public Map<String, Object> resolveApproval(String runId, int stepIndex, String decision) {
    Map<String, Object> out = new LinkedHashMap<>();
    PendingRun pending = pendingRuns.get(runId);
    if (pending == null) {
      out.put("ok", false);
      out.put("error", "找不到待审批 run（可能已过期或已处理）");
      return out;
    }
    if (stepIndex < 0 || stepIndex >= pending.steps.size()) {
      out.put("ok", false);
      out.put("error", "stepIndex 越界");
      return out;
    }
    Map<String, Object> step = pending.steps.get(stepIndex);
    if (!STATUS_PENDING.equals(String.valueOf(step.get("status")))) {
      out.put("ok", false);
      out.put("error", "该步不是待审批状态");
      return out;
    }

    String tool = String.valueOf(step.get("tool"));
    boolean approve = "approve".equalsIgnoreCase(decision);
    Map<String, Object> result;
    String status;
    String answer;

    if (!approve) {
      status = STATUS_REJECTED;
      result = Map.of("ok", true, "decision", "reject", "message", "用户拒绝执行写操作");
      answer = "已拒绝执行「" + tool + "」，模拟盘未改动。";
    } else {
      @SuppressWarnings("unchecked")
      Map<String, Object> args =
          step.get("args") instanceof Map<?, ?> m
              ? (Map<String, Object>) m
              : Map.of();
      result = executeWriteTool(tool, args);
      status = STATUS_EXECUTED;
      answer = summarizeWriteResult(tool, result);
    }

    Map<String, Object> updated = new LinkedHashMap<>(step);
    updated.put("status", status);
    updated.put("result", result);
    pending.steps.set(stepIndex, updated);
    pendingRuns.remove(runId);

    out.put("ok", true);
    out.put("runId", runId);
    out.put("stepIndex", stepIndex);
    out.put("step", updated);
    out.put("steps", pending.steps);
    out.put("answer", answer);
    return out;
  }

  private AgentRun planRag(String goal, Integer topK) {
    String runId = newRunId();
    List<Map<String, Object>> steps = new ArrayList<>();

    Map<String, Object> statsResult =
        Map.of(
            "chunkCount", ragIndexService.size(),
            "retrieveMode", ragIndexService.defaultRetrieveMode());
    steps.add(step(runId, 0, TOOL_STATS, Map.of(), statsResult, STATUS_OK, null));

    List<Citation> citations = List.of();
    String answer;
    if (ragIndexService.size() == 0) {
      answer = "资料不足：索引为空。请先 POST /rag/rebuild 或上传文档后再试。";
    } else {
      int k = topK == null || topK < 1 ? 4 : topK;
      List<KeywordRetriever.ScoredChunk> hits = ragIndexService.retrieve(goal, k);
      citations = RagPromptBuilder.toCitations(hits);
      Map<String, Object> searchResult = new LinkedHashMap<>();
      searchResult.put("hitCount", hits.size());
      searchResult.put("citations", citations);
      steps.add(step(runId, 1, TOOL_SEARCH, Map.of("query", goal, "topK", k), searchResult, STATUS_OK, null));

      answer =
          "（Agent Mock）已调用工具 "
              + TOOL_SEARCH
              + "，再综合回答：\n\n"
              + RagPromptBuilder.buildMockAnswer(goal, hits);
    }
    return new AgentRun(runId, goal, steps, citations, answer, toolCatalog());
  }

  private AgentRun planStock(String goal) {
    String runId = newRunId();
    List<Map<String, Object>> steps = new ArrayList<>();

    Map<String, Object> market = stockSignalClient.marketSummary();
    steps.add(step(runId, steps.size(), TOOL_STOCK_MARKET, Map.of(), trimResult(market), STATUS_OK, null));

    Map<String, Object> paper = stockSignalClient.paperSummary();
    steps.add(step(runId, steps.size(), TOOL_STOCK_PAPER, Map.of(), trimResult(paper), STATUS_OK, null));

    boolean wantSignals =
        containsAny(goal, "信号", "买", "建仓", "开仓", "可买", "tick", "跑一", "执行", "交易");
    Map<String, Object> signals = Map.of();
    if (wantSignals && steps.size() < MAX_STEPS) {
      signals = stockSignalClient.signalsSummary();
      steps.add(
          step(runId, steps.size(), TOOL_STOCK_SIGNALS, Map.of(), trimResult(signals), STATUS_OK, null));
    }

    String writeTool = null;
    Map<String, Object> writeArgs = Map.of();
    String preview = null;
    if (containsAny(goal, "重置", "reset", "清仓归零")) {
      writeTool = TOOL_STOCK_RESET;
      preview = "将重置模拟盘现金/持仓/成交记录（不可自动恢复）";
    } else if (containsAny(goal, "暂停", "关闭模拟", "toggle", "启用模拟", "打开模拟")) {
      writeTool = TOOL_STOCK_TOGGLE;
      boolean enable = containsAny(goal, "启用", "打开", "开启");
      writeArgs = Map.of("enabled", enable);
      preview = enable ? "将启用模拟盘自动交易开关" : "将关闭/切换模拟盘自动交易开关";
    } else if (containsAny(goal, "tick", "跑一", "执行", "下单", "买卖", "交易一笔", "帮我买", "同意")) {
      writeTool = TOOL_STOCK_TICK;
      preview = "将按扁平 v5b 规则对模拟盘执行一次 tick（可能买入/卖出）";
    }

    String answer = buildStockAnswer(market, paper, signals, writeTool);
    if (writeTool != null && steps.size() < MAX_STEPS) {
      int idx = steps.size();
      Map<String, Object> pendingStep =
          step(runId, idx, writeTool, writeArgs, null, STATUS_PENDING, preview);
      steps.add(pendingStep);
      pendingRuns.put(runId, new PendingRun(runId, new ArrayList<>(steps), idx));
      answer =
          answer
              + "\n\n⚠ 下一步写操作「"
              + writeTool
              + "」等待人工确认（HITL）："
              + preview
              + "。请在对话里点「同意执行」或「拒绝」。";
    }

    return new AgentRun(runId, goal, steps, List.of(), answer, toolCatalog());
  }

  private Map<String, Object> executeWriteTool(String tool, Map<String, Object> args) {
    return switch (tool) {
      case TOOL_STOCK_TICK -> stockSignalClient.paperTick();
      case TOOL_STOCK_RESET -> stockSignalClient.paperReset();
      case TOOL_STOCK_TOGGLE -> {
        Boolean enabled = null;
        if (args != null && args.get("enabled") instanceof Boolean b) {
          enabled = b;
        }
        yield stockSignalClient.paperToggle(enabled);
      }
      default -> Map.of("ok", false, "error", "未知写工具: " + tool);
    };
  }

  private static String summarizeWriteResult(String tool, Map<String, Object> result) {
    if (result == null || Boolean.FALSE.equals(result.get("ok"))) {
      return "写工具「" + tool + "」执行失败：" + (result == null ? "null" : result.get("error"));
    }
    if (TOOL_STOCK_TICK.equals(tool)) {
      Object actions = result.get("actions");
      Object equity = result.get("equity");
      return "已执行模拟 tick。「actions」="
          + String.valueOf(actions)
          + "；当前权益≈"
          + String.valueOf(equity)
          + "。";
    }
    if (TOOL_STOCK_RESET.equals(tool)) {
      return "模拟盘已重置。";
    }
    if (TOOL_STOCK_TOGGLE.equals(tool)) {
      return "模拟盘开关已更新：enabled=" + result.get("enabled");
    }
    return "写工具「" + tool + "」已执行。";
  }

  private static String buildStockAnswer(
      Map<String, Object> market, Map<String, Object> paper, Map<String, Object> signals, String writeTool) {
    StringBuilder sb = new StringBuilder();
    sb.append("（股票 Agent）已查询模拟盘相关工具。\n\n");
    if (Boolean.FALSE.equals(market.get("ok"))) {
      sb.append("- 大盘：").append(market.get("error")).append('\n');
    } else {
      Object m = market.get("market");
      Object build = market.get("build");
      sb.append("- 大盘/建仓窗：market=").append(brief(m)).append("；build=").append(brief(build)).append('\n');
    }
    if (Boolean.FALSE.equals(paper.get("ok"))) {
      sb.append("- 模拟盘：").append(paper.get("error")).append('\n');
    } else {
      sb.append("- 模拟盘：现金=")
          .append(paper.get("cash"))
          .append("；权益=")
          .append(paper.get("equity"))
          .append("；持仓数=")
          .append(sizeOf(paper.get("positions")))
          .append('\n');
    }
    if (signals != null && !signals.isEmpty()) {
      if (Boolean.FALSE.equals(signals.get("ok"))) {
        sb.append("- 信号：").append(signals.get("error")).append('\n');
      } else {
        sb.append("- 可开仓摘要：").append(brief(signals.get("openable"))).append('\n');
        sb.append("- 可买数：").append(signals.get("buyCount")).append('\n');
      }
    }
    if (writeTool == null) {
      sb.append("\n如需按 v5b 真正改模拟盘，请再说「帮我 tick 一笔」——写操作会走人工确认。");
    }
    return sb.toString();
  }

  private static Object sizeOf(Object positions) {
    if (positions instanceof Map<?, ?> m) {
      return m.size();
    }
    if (positions instanceof List<?> l) {
      return l.size();
    }
    return positions == null ? 0 : "?";
  }

  private static String brief(Object o) {
    if (o == null) {
      return "null";
    }
    String s = String.valueOf(o);
    return s.length() > 180 ? s.substring(0, 180) + "…" : s;
  }

  /** 控制 SSE/前端体积，避免整表行情灌进轨迹。 */
  @SuppressWarnings("unchecked")
  private static Map<String, Object> trimResult(Map<String, Object> raw) {
    if (raw == null) {
      return Map.of("ok", false, "error", "null");
    }
    if (Boolean.FALSE.equals(raw.get("ok"))) {
      return raw;
    }
    Map<String, Object> out = new LinkedHashMap<>();
    out.put("ok", raw.getOrDefault("ok", true));
    for (String key :
        List.of(
            "market",
            "build",
            "flat",
            "cash",
            "equity",
            "enabled",
            "buyCount",
            "openable",
            "positions",
            "summary",
            "regime",
            "allow",
            "reason",
            "actions",
            "error")) {
      if (raw.containsKey(key)) {
        Object v = raw.get(key);
        if (v instanceof List<?> list && list.size() > 12) {
          out.put(key, list.subList(0, 12));
          out.put(key + "Truncated", true);
        } else {
          out.put(key, v);
        }
      }
    }
    // sectors summary 可能把 rows 放进 summary
    if (raw.get("summary") instanceof Map<?, ?> sm) {
      out.put("summary", sm);
    }
    return out;
  }

  private static boolean isStockIntent(String goal) {
    return containsAny(
        goal,
        "持仓",
        "模拟",
        "建仓",
        "开仓",
        "tick",
        "自选",
        "大盘",
        "买卖",
        "股票",
        "paper",
        "权益",
        "清仓",
        "重置模拟",
        "v5b",
        "可买");
  }

  private static boolean containsAny(String text, String... keys) {
    if (text == null || text.isEmpty()) {
      return false;
    }
    String t = text.toLowerCase(Locale.ROOT);
    for (String k : keys) {
      if (k != null && !k.isEmpty() && t.contains(k.toLowerCase(Locale.ROOT))) {
        return true;
      }
    }
    return false;
  }

  private static Map<String, Object> step(
      String runId,
      int stepIndex,
      String tool,
      Object args,
      Object result,
      String status,
      String preview) {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("tool", tool);
    m.put("args", args == null ? Map.of() : args);
    m.put("status", status);
    m.put("runId", runId);
    m.put("stepIndex", stepIndex);
    if (result != null) {
      m.put("result", result);
    }
    if (preview != null) {
      m.put("preview", preview);
    }
    return m;
  }

  private static String newRunId() {
    return UUID.randomUUID().toString().replace("-", "").substring(0, 16);
  }

  private record PendingRun(String runId, List<Map<String, Object>> steps, int pendingStepIndex) {}

  public record AgentRun(
      String runId,
      String goal,
      List<Map<String, Object>> steps,
      List<Citation> citations,
      String answer,
      List<Map<String, Object>> tools) {}
}
