package com.honoka.api.llm;

/**
 * OpenAI 兼容 Chat API 配置（第 2 跳真流式）。
 *
 * 绑定环境变量 / 根 .env：OPENAI_API_BASE、OPENAI_API_KEY、OPENAI_MODEL。
 */
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "honoka.llm")
public class LlmProperties {

  /** 如 https://api.openai.com/v1 或 http://127.0.0.1:11434/v1 */
  private String apiBase = "https://api.openai.com/v1";

  /** 空则未配置，真流式接口应返回友好错误 */
  private String apiKey = "";

  private String model = "gpt-4o-mini";

  /**
   * Embedding 模型（OpenAI：text-embedding-3-small；Ollama 例：nomic-embed-text）。
   * 空则回退到 chat model（少数兼容网关共用名）。
   */
  private String embeddingModel = "text-embedding-3-small";

  /** 知识库问答宜偏低 */
  private double temperature = 0.2;

  private int maxTokens = 1024;

  public String getApiBase() {
    return apiBase;
  }

  public void setApiBase(String apiBase) {
    this.apiBase = apiBase;
  }

  public String getApiKey() {
    return apiKey;
  }

  public void setApiKey(String apiKey) {
    this.apiKey = apiKey;
  }

  public String getModel() {
    return model;
  }

  public void setModel(String model) {
    this.model = model;
  }

  public String getEmbeddingModel() {
    return embeddingModel;
  }

  public void setEmbeddingModel(String embeddingModel) {
    this.embeddingModel = embeddingModel;
  }

  /** 实际用于 /embeddings 的模型名 */
  public String resolvedEmbeddingModel() {
    if (embeddingModel != null && !embeddingModel.isBlank()) {
      return embeddingModel.trim();
    }
    return model == null ? "" : model.trim();
  }

  public double getTemperature() {
    return temperature;
  }

  public void setTemperature(double temperature) {
    this.temperature = temperature;
  }

  public int getMaxTokens() {
    return maxTokens;
  }

  public void setMaxTokens(int maxTokens) {
    this.maxTokens = maxTokens;
  }

  public boolean isConfigured() {
    return apiKey != null && !apiKey.isBlank();
  }

  /** 去掉末尾斜杠，便于拼 /chat/completions */
  public String normalizedBase() {
    String base = apiBase == null ? "" : apiBase.trim();
    while (base.endsWith("/")) {
      base = base.substring(0, base.length() - 1);
    }
    return base;
  }
}
