package com.honoka.api.agent;

/**
 * 代理本地 tools/stock-signal Flask（第 3 跳 Agent 工具执行层）。
 * 只读自动；写操作由 Orchestrator HITL 门闸后再调。
 */
import com.honoka.api.config.HonokaProperties;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

@Component
public class StockSignalClient {

  private final RestClient client;

  public StockSignalClient(HonokaProperties props) {
    String base =
        props.getStockSignalBaseUrl() == null || props.getStockSignalBaseUrl().isBlank()
            ? "http://127.0.0.1:8765"
            : props.getStockSignalBaseUrl().replaceAll("/$", "");
    SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
    factory.setConnectTimeout(Duration.ofSeconds(3));
    factory.setReadTimeout(Duration.ofSeconds(20));
    this.client = RestClient.builder().baseUrl(base).requestFactory(factory).build();
  }

  public Map<String, Object> marketSummary() {
    return get("/api/sectors?summary=1");
  }

  public Map<String, Object> signalsSummary() {
    return get("/api/signals?summary=1");
  }

  public Map<String, Object> paperSummary() {
    return get("/api/paper?summary=1");
  }

  public Map<String, Object> paperTick() {
    return post("/api/paper/tick", Map.of());
  }

  public Map<String, Object> paperReset() {
    return post("/api/paper/reset", Map.of());
  }

  public Map<String, Object> paperToggle(Boolean enabled) {
    Map<String, Object> body = new LinkedHashMap<>();
    if (enabled != null) {
      body.put("enabled", enabled);
    }
    return post("/api/paper/toggle", body);
  }

  @SuppressWarnings("unchecked")
  private Map<String, Object> get(String path) {
    try {
      Map<String, Object> body = client.get().uri(path).retrieve().body(Map.class);
      if (body == null) {
        return err("empty response");
      }
      return body;
    } catch (Exception e) {
      return err(e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage());
    }
  }

  @SuppressWarnings("unchecked")
  private Map<String, Object> post(String path, Map<String, Object> body) {
    try {
      Map<String, Object> resp =
          client.post().uri(path).body(body == null ? Map.of() : body).retrieve().body(Map.class);
      if (resp == null) {
        return err("empty response");
      }
      return resp;
    } catch (Exception e) {
      return err(e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage());
    }
  }

  private static Map<String, Object> err(String message) {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("ok", false);
    m.put(
        "error",
        "stock-signal 不可达或失败："
            + message
            + "（请先在 tools/stock-signal 启动 python app.py，并检查 STOCK_SIGNAL_BASE_URL）");
    return m;
  }
}
