package com.honoka.api.rag;

/**
 * 混合检索：关键词 + 稠密向量余弦（有真 Embedding 用真向量，否则 n-gram 占位）
 *
 * 第 2 跳：真 Embedding 缓存于 data/index/embeddings.json；形状不变，可换 Milvus。
 */
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

public final class HybridRetriever {

  private final KeywordRetriever keyword = new KeywordRetriever();

  /**
   * @param mode keyword | vector | hybrid
   * @param vectorWeight hybrid 时向量权重 0～1
   * @param queryDense 查询真向量；null 则回退 n-gram
   * @param chunkDense chunkId → 真向量；空则回退 n-gram
   */
  public List<KeywordRetriever.ScoredChunk> retrieve(
      List<ChunkRecord> corpus,
      String query,
      int topK,
      String mode,
      double vectorWeight,
      float[] queryDense,
      Map<String, float[]> chunkDense) {
    if (corpus == null || corpus.isEmpty() || query == null || query.isBlank()) {
      return List.of();
    }
    int k = Math.max(1, topK);
    String m = mode == null ? "hybrid" : mode.trim().toLowerCase(Locale.ROOT);

    if ("keyword".equals(m)) {
      return keyword.retrieve(corpus, query, k);
    }

    boolean useDense =
        queryDense != null
            && queryDense.length > 0
            && chunkDense != null
            && !chunkDense.isEmpty();

    Map<String, Double> qNgram = useDense ? Map.of() : bagOfNgrams(query, 2);
    if (!useDense && qNgram.isEmpty()) {
      return keyword.retrieve(corpus, query, k);
    }

    List<KeywordRetriever.ScoredChunk> keywordHits =
        keyword.retrieve(corpus, query, Math.max(k * 3, 12));
    Map<String, Double> kwScores = new HashMap<>();
    double maxKw = 1e-9;
    for (KeywordRetriever.ScoredChunk h : keywordHits) {
      kwScores.put(h.chunk().id(), h.score());
      maxKw = Math.max(maxKw, h.score());
    }

    double w = Math.min(1.0, Math.max(0.0, vectorWeight));
    if ("vector".equals(m)) {
      w = 1.0;
    }

    List<KeywordRetriever.ScoredChunk> scored = new ArrayList<>();
    for (ChunkRecord chunk : corpus) {
      double cos;
      if (useDense) {
        float[] cVec = chunkDense.get(chunk.id());
        cos = cVec == null ? 0 : cosineDense(queryDense, cVec);
      } else {
        cos = cosine(qNgram, bagOfNgrams(chunk.text(), 2));
      }
      double kw = kwScores.getOrDefault(chunk.id(), 0.0) / maxKw;
      double hybrid = (1.0 - w) * kw + w * cos;
      // 真向量阈值略抬高：稠密余弦常在 0.2～0.8
      double minHybrid = useDense ? 0.05 : 0.02;
      double minCos = useDense ? 0.15 : 0.08;
      if (hybrid > minHybrid || cos > minCos) {
        scored.add(new KeywordRetriever.ScoredChunk(chunk, hybrid));
      }
    }
    scored.sort(
        Comparator.comparingDouble(KeywordRetriever.ScoredChunk::score)
            .reversed()
            .thenComparing(s -> s.chunk().id()));
    if (scored.size() <= k) {
      return scored;
    }
    return scored.subList(0, k);
  }

  /** 兼容旧调用：无真向量 → n-gram */
  public List<KeywordRetriever.ScoredChunk> retrieve(
      List<ChunkRecord> corpus, String query, int topK, String mode, double vectorWeight) {
    return retrieve(corpus, query, topK, mode, vectorWeight, null, null);
  }

  /** 字符 n-gram TF 袋（无 Key / 未建向量时的占位） */
  static Map<String, Double> bagOfNgrams(String text, int n) {
    Map<String, Double> bag = new HashMap<>();
    if (text == null || text.isBlank() || n < 1) {
      return bag;
    }
    String s = text.toLowerCase(Locale.ROOT).replaceAll("\\s+", "");
    if (s.length() < n) {
      bag.put(s, 1.0);
      return bag;
    }
    for (int i = 0; i <= s.length() - n; i++) {
      String gram = s.substring(i, i + n);
      bag.merge(gram, 1.0, Double::sum);
    }
    return bag;
  }

  static double cosine(Map<String, Double> a, Map<String, Double> b) {
    if (a.isEmpty() || b.isEmpty()) {
      return 0;
    }
    double dot = 0;
    double na = 0;
    double nb = 0;
    for (Map.Entry<String, Double> e : a.entrySet()) {
      double av = e.getValue();
      na += av * av;
      Double bv = b.get(e.getKey());
      if (bv != null) {
        dot += av * bv;
      }
    }
    for (double bv : b.values()) {
      nb += bv * bv;
    }
    if (na <= 0 || nb <= 0) {
      return 0;
    }
    return dot / (Math.sqrt(na) * Math.sqrt(nb));
  }

  static double cosineDense(float[] a, float[] b) {
    if (a == null || b == null || a.length == 0 || a.length != b.length) {
      return 0;
    }
    double dot = 0;
    double na = 0;
    double nb = 0;
    for (int i = 0; i < a.length; i++) {
      double av = a[i];
      double bv = b[i];
      dot += av * bv;
      na += av * av;
      nb += bv * bv;
    }
    if (na <= 0 || nb <= 0) {
      return 0;
    }
    return dot / (Math.sqrt(na) * Math.sqrt(nb));
  }

  public Set<String> debugTokens(String query) {
    return KeywordRetriever.tokenize(query);
  }
}
