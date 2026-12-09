package com.honoka.api.rag;

/**
 * 本地稠密向量缓存（第 2 跳真 Embedding）。
 *
 * 为何先落盘 JSON 而非 Milvus：零运维、形状与 Citation 解耦；面试可讲「生产换向量库只换存储」。
 */
import com.fasterxml.jackson.databind.ObjectMapper;
import com.honoka.api.llm.OpenAiCompatClient;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

@Component
public class EmbeddingStore {

  private static final Logger log = LoggerFactory.getLogger(EmbeddingStore.class);
  private static final String FILE = "embeddings.json";
  private static final int BATCH = 32;

  private final OpenAiCompatClient llm;
  private final ObjectMapper mapper;
  private final ConcurrentHashMap<String, float[]> vectors = new ConcurrentHashMap<>();
  private volatile String modelUsed = "";
  private volatile boolean denseReady = false;

  public EmbeddingStore(OpenAiCompatClient llm, ObjectMapper mapper) {
    this.llm = llm;
    this.mapper = mapper;
  }

  public boolean isDenseReady() {
    return denseReady && !vectors.isEmpty();
  }

  public int size() {
    return vectors.size();
  }

  public String modelUsed() {
    return modelUsed;
  }

  public float[] get(String chunkId) {
    return vectors.get(chunkId);
  }

  public Map<String, float[]> snapshot() {
    return Map.copyOf(vectors);
  }

  public void clear() {
    vectors.clear();
    denseReady = false;
    modelUsed = "";
  }

  public void loadFrom(Path indexDir) {
    Path file = indexDir.resolve(FILE);
    if (!Files.isRegularFile(file)) {
      clear();
      return;
    }
    try {
      CachedFile cached = mapper.readValue(file.toFile(), CachedFile.class);
      vectors.clear();
      if (cached.vectors != null) {
        for (Map.Entry<String, List<Float>> e : cached.vectors.entrySet()) {
          List<Float> list = e.getValue();
          if (list == null || list.isEmpty()) {
            continue;
          }
          float[] arr = new float[list.size()];
          for (int i = 0; i < list.size(); i++) {
            arr[i] = list.get(i) == null ? 0f : list.get(i);
          }
          vectors.put(e.getKey(), arr);
        }
      }
      modelUsed = cached.model == null ? "" : cached.model;
      denseReady = !vectors.isEmpty();
      log.info("Embedding 缓存加载：{} 条 · model={}", vectors.size(), modelUsed);
    } catch (IOException e) {
      log.warn("读取 Embedding 缓存失败：{}", e.getMessage());
      clear();
    }
  }

  /**
   * 对全部切片算向量并落盘。未配 Key 时清空稠密缓存并返回 skipped。
   *
   * @return 摘要：embedded / skipped / model / file
   */
  public Map<String, Object> rebuild(List<ChunkRecord> chunks, Path indexDir) throws Exception {
    Files.createDirectories(indexDir);
    Path file = indexDir.resolve(FILE);

    if (!llm.isConfigured()) {
      clear();
      if (Files.exists(file)) {
        Files.deleteIfExists(file);
      }
      log.info("未配置 OPENAI_API_KEY：跳过真 Embedding，检索回退 n-gram");
      return Map.of(
          "embedded", 0,
          "skipped", true,
          "reason", "no_api_key",
          "file", file.toString());
    }

    Map<String, float[]> next = new LinkedHashMap<>();
    List<ChunkRecord> list = chunks == null ? List.of() : chunks;
    for (int i = 0; i < list.size(); i += BATCH) {
      int end = Math.min(i + BATCH, list.size());
      List<ChunkRecord> batch = list.subList(i, end);
      List<String> texts = new ArrayList<>(batch.size());
      for (ChunkRecord c : batch) {
        texts.add(c.text());
      }
      List<float[]> embs = llm.embed(texts);
      for (int j = 0; j < batch.size(); j++) {
        next.put(batch.get(j).id(), embs.get(j));
      }
    }

    vectors.clear();
    vectors.putAll(next);
    modelUsed = llm.embeddingModel();
    denseReady = !vectors.isEmpty();

    CachedFile out = new CachedFile();
    out.model = modelUsed;
    out.dim = denseReady ? vectors.values().iterator().next().length : 0;
    out.vectors = new HashMap<>();
    for (Map.Entry<String, float[]> e : vectors.entrySet()) {
      List<Float> row = new ArrayList<>(e.getValue().length);
      for (float v : e.getValue()) {
        row.add(v);
      }
      out.vectors.put(e.getKey(), row);
    }
    mapper.writerWithDefaultPrettyPrinter().writeValue(file.toFile(), out);
    log.info("Embedding 重建完成：{} 条 · dim={} · {}", vectors.size(), out.dim, file);

    Map<String, Object> summary = new LinkedHashMap<>();
    summary.put("embedded", vectors.size());
    summary.put("skipped", false);
    summary.put("model", modelUsed);
    summary.put("dim", out.dim);
    summary.put("file", file.toString());
    return summary;
  }

  /** 查询句即时 Embedding（检索时调用） */
  public float[] embedQuery(String query) throws Exception {
    if (!llm.isConfigured() || query == null || query.isBlank()) {
      return null;
    }
    List<float[]> one = llm.embed(List.of(query));
    return one.isEmpty() ? null : one.get(0);
  }

  public static class CachedFile {
    public String model;
    public int dim;
    public Map<String, List<Float>> vectors;
  }
}
