package com.honoka.api.llm;

/**
 * OpenAI 兼容 Chat Completions 真流式客户端（第 2 跳）。
 *
 * 为何手写 HttpClient：少依赖、教学路径清晰；解析 SSE data: JSON / [DONE]。
 * Abort：调用方设 cancelled=true 后停止读流并尽量断开连接。
 */
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Consumer;
import org.springframework.stereotype.Component;

@Component
public class OpenAiCompatClient {

  public record ChatMessage(String role, String content) {}

  private final LlmProperties props;
  private final ObjectMapper mapper;
  private final HttpClient http =
      HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(20)).build();

  public OpenAiCompatClient(LlmProperties props, ObjectMapper mapper) {
    this.props = props;
    this.mapper = mapper;
  }

  public boolean isConfigured() {
    return props.isConfigured();
  }

  public String model() {
    return props.getModel();
  }

  public String embeddingModel() {
    return props.resolvedEmbeddingModel();
  }

  /**
   * 批量 Embedding（OpenAI 兼容 POST /embeddings）。
   * 为何单独接口：检索向量与对话模型往往不同；重建索引时一次性算完缓存本地。
   *
   * @return 与 input 等长的 float 向量列表
   */
  public List<float[]> embed(List<String> texts) throws Exception {
    if (!props.isConfigured()) {
      throw new IllegalStateException("未配置 OPENAI_API_KEY，无法计算 Embedding");
    }
    if (texts == null || texts.isEmpty()) {
      return List.of();
    }
    ObjectNode body = mapper.createObjectNode();
    body.put("model", props.resolvedEmbeddingModel());
    ArrayNode input = body.putArray("input");
    for (String t : texts) {
      input.add(t == null ? "" : t);
    }

    HttpRequest request =
        HttpRequest.newBuilder()
            .uri(URI.create(props.normalizedBase() + "/embeddings"))
            .timeout(Duration.ofMinutes(2))
            .header("Content-Type", "application/json")
            .header("Authorization", "Bearer " + props.getApiKey().trim())
            .POST(HttpRequest.BodyPublishers.ofString(body.toString(), StandardCharsets.UTF_8))
            .build();

    HttpResponse<String> response =
        http.send(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
    if (response.statusCode() >= 400) {
      throw new IllegalStateException(
          "Embedding HTTP " + response.statusCode() + ": " + shorten(response.body(), 400));
    }

    JsonNode root = mapper.readTree(response.body());
    JsonNode data = root.path("data");
    if (!data.isArray()) {
      throw new IllegalStateException("Embedding 响应无 data 数组");
    }
    // OpenAI 可能乱序，按 index 排
    float[][] ordered = new float[texts.size()][];
    for (JsonNode item : data) {
      int idx = item.path("index").asInt(-1);
      JsonNode emb = item.path("embedding");
      if (idx < 0 || idx >= ordered.length || !emb.isArray()) {
        continue;
      }
      float[] vec = new float[emb.size()];
      for (int i = 0; i < emb.size(); i++) {
        vec[i] = (float) emb.get(i).asDouble();
      }
      ordered[idx] = vec;
    }
    List<float[]> out = new java.util.ArrayList<>(texts.size());
    for (int i = 0; i < ordered.length; i++) {
      if (ordered[i] == null) {
        throw new IllegalStateException("Embedding 缺少 index=" + i);
      }
      out.add(ordered[i]);
    }
    return out;
  }

  /**
   * 流式聊天；onDelta 每次增量文本；正常结束 onComplete；失败 onError。
   *
   * @param cancelled 前端 Abort / SseEmitter 关闭时置 true
   */
  public void streamChat(
      List<ChatMessage> messages,
      Consumer<String> onDelta,
      Runnable onComplete,
      Consumer<Exception> onError,
      AtomicBoolean cancelled) {
    if (!props.isConfigured()) {
      onError.accept(new IllegalStateException("未配置 OPENAI_API_KEY（请在仓库根 .env 填写）"));
      return;
    }
    try {
      ObjectNode body = mapper.createObjectNode();
      body.put("model", props.getModel());
      body.put("stream", true);
      body.put("temperature", props.getTemperature());
      body.put("max_tokens", props.getMaxTokens());
      ArrayNode arr = body.putArray("messages");
      for (ChatMessage m : messages) {
        ObjectNode item = arr.addObject();
        item.put("role", m.role());
        item.put("content", m.content());
      }

      HttpRequest request =
          HttpRequest.newBuilder()
              .uri(URI.create(props.normalizedBase() + "/chat/completions"))
              .timeout(Duration.ofMinutes(5))
              .header("Content-Type", "application/json")
              .header("Authorization", "Bearer " + props.getApiKey().trim())
              .POST(HttpRequest.BodyPublishers.ofString(body.toString(), StandardCharsets.UTF_8))
              .build();

      HttpResponse<InputStream> response =
          http.send(request, HttpResponse.BodyHandlers.ofInputStream());

      if (response.statusCode() >= 400) {
        String err = new String(response.body().readAllBytes(), StandardCharsets.UTF_8);
        onError.accept(
            new IllegalStateException(
                "LLM HTTP " + response.statusCode() + ": " + shorten(err, 400)));
        return;
      }

      try (BufferedReader reader =
          new BufferedReader(new InputStreamReader(response.body(), StandardCharsets.UTF_8))) {
        String line;
        while ((line = reader.readLine()) != null) {
          if (cancelled.get()) {
            break;
          }
          if (line.isEmpty()) {
            continue;
          }
          if (!line.startsWith("data:")) {
            continue;
          }
          String data = line.substring(5).trim();
          if (data.isEmpty()) {
            continue;
          }
          if ("[DONE]".equals(data)) {
            break;
          }
          String delta = extractDelta(data);
          if (delta != null && !delta.isEmpty()) {
            onDelta.accept(delta);
          }
        }
      }

      if (!cancelled.get()) {
        onComplete.run();
      }
    } catch (Exception ex) {
      if (!cancelled.get()) {
        onError.accept(ex);
      }
    }
  }

  private String extractDelta(String json) throws Exception {
    JsonNode root = mapper.readTree(json);
    JsonNode choices = root.path("choices");
    if (!choices.isArray() || choices.isEmpty()) {
      return "";
    }
    JsonNode delta = choices.get(0).path("delta");
    JsonNode content = delta.path("content");
    if (content.isMissingNode() || content.isNull()) {
      // 部分兼容实现把文本放在 text / message.content
      JsonNode text = choices.get(0).path("text");
      if (text.isTextual()) {
        return text.asText();
      }
      return "";
    }
    return content.asText("");
  }

  private static String shorten(String s, int max) {
    if (s == null) {
      return "";
    }
    String t = s.replaceAll("\\s+", " ").trim();
    return t.length() <= max ? t : t.substring(0, max) + "…";
  }
}
