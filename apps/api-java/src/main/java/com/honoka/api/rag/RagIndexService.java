package com.honoka.api.rag;

/**
 * RAG 索引：扫描 samples + uploads → 切片 → chunks.json + 可选 embeddings.json
 *
 * 第 2 跳：重建时若已配 OPENAI_API_KEY 则算真 Embedding；否则检索回退 n-gram。
 */
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.honoka.api.config.HonokaProperties;
import jakarta.annotation.PostConstruct;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.stream.Stream;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

@Service
public class RagIndexService {

  private static final Logger log = LoggerFactory.getLogger(RagIndexService.class);
  private static final Set<String> ALLOWED_EXT = Set.of(".md", ".txt");
  private static final String GITKEEP = ".gitkeep";
  private static final String CACHE_FILE = "chunks.json";

  private final Path samplesDir;
  private final Path uploadsDir;
  private final Path indexDir;
  private final TextChunker chunker;
  private final HybridRetriever retriever = new HybridRetriever();
  private final EmbeddingStore embeddingStore;
  private final ObjectMapper mapper;
  private final int defaultTopK;
  private final String defaultMode;
  private final double vectorWeight;

  /** 线程安全可读快照；重建时整体替换 */
  private final CopyOnWriteArrayList<ChunkRecord> chunks = new CopyOnWriteArrayList<>();

  public RagIndexService(
      HonokaProperties props, ObjectMapper mapper, EmbeddingStore embeddingStore) {
    this.samplesDir = Paths.get(props.getSamplesDir()).toAbsolutePath().normalize();
    this.uploadsDir = Paths.get(props.getUploadsDir()).toAbsolutePath().normalize();
    this.indexDir = Paths.get(props.getIndexDir()).toAbsolutePath().normalize();
    this.chunker = new TextChunker(props.getRagChunkSize(), props.getRagChunkOverlap());
    this.defaultTopK = props.getRagTopK();
    this.defaultMode = props.getRagMode() == null ? "hybrid" : props.getRagMode();
    this.vectorWeight = props.getRagVectorWeight();
    this.mapper = mapper;
    this.embeddingStore = embeddingStore;
  }

  @PostConstruct
  void init() throws Exception {
    Files.createDirectories(samplesDir);
    Files.createDirectories(uploadsDir);
    Files.createDirectories(indexDir);
    if (!loadCache()) {
      rebuild();
    } else {
      embeddingStore.loadFrom(indexDir);
    }
  }

  public synchronized Map<String, Object> rebuild() throws Exception {
    List<ChunkRecord> built = new ArrayList<>();
    ingestDir(samplesDir, "samples", built);
    ingestDir(uploadsDir, "uploads", built);
    chunks.clear();
    chunks.addAll(built);
    Path cache = indexDir.resolve(CACHE_FILE);
    mapper.writerWithDefaultPrettyPrinter().writeValue(cache.toFile(), built);
    log.info("RAG 索引重建完成：{} 个切片 → {}", built.size(), cache);

    Map<String, Object> embSummary = embeddingStore.rebuild(built, indexDir);

    Map<String, Object> out = new LinkedHashMap<>();
    out.put("chunkCount", built.size());
    out.put("samplesDir", samplesDir.toString());
    out.put("uploadsDir", uploadsDir.toString());
    out.put("cacheFile", cache.toString());
    out.put("embedding", embSummary);
    out.put("denseReady", embeddingStore.isDenseReady());
    return out;
  }

  public List<ChunkRecord> allChunks() {
    return List.copyOf(chunks);
  }

  public int size() {
    return chunks.size();
  }

  public boolean denseReady() {
    return embeddingStore.isDenseReady();
  }

  public Map<String, Object> embeddingStats() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("denseReady", embeddingStore.isDenseReady());
    m.put("vectorCount", embeddingStore.size());
    m.put("model", embeddingStore.modelUsed());
    return m;
  }

  public List<KeywordRetriever.ScoredChunk> retrieve(String query, Integer topK) {
    return retrieve(query, topK, null);
  }

  public List<KeywordRetriever.ScoredChunk> retrieve(String query, Integer topK, String mode) {
    int k = topK == null || topK < 1 ? defaultTopK : topK;
    String m = mode == null || mode.isBlank() ? defaultMode : mode;

    float[] qVec = null;
    Map<String, float[]> chunkVecs = null;
    if (embeddingStore.isDenseReady() && !"keyword".equalsIgnoreCase(m)) {
      try {
        qVec = embeddingStore.embedQuery(query);
        if (qVec != null) {
          chunkVecs = embeddingStore.snapshot();
        }
      } catch (Exception e) {
        log.warn("查询 Embedding 失败，回退 n-gram：{}", e.getMessage());
      }
    }

    return retriever.retrieve(chunks, query, k, m, vectorWeight, qVec, chunkVecs);
  }

  public String defaultRetrieveMode() {
    return defaultMode;
  }

  private boolean loadCache() {
    Path cache = indexDir.resolve(CACHE_FILE);
    if (!Files.isRegularFile(cache)) {
      return false;
    }
    try {
      List<ChunkRecord> loaded =
          mapper.readValue(cache.toFile(), new TypeReference<List<ChunkRecord>>() {});
      chunks.clear();
      chunks.addAll(loaded);
      log.info("RAG 索引自缓存加载：{} 个切片", loaded.size());
      return true;
    } catch (IOException e) {
      log.warn("读取索引缓存失败，将重建：{}", e.getMessage());
      return false;
    }
  }

  private void ingestDir(Path dir, String source, List<ChunkRecord> out) throws IOException {
    if (!Files.isDirectory(dir)) {
      return;
    }
    try (Stream<Path> stream = Files.list(dir)) {
      for (Path file : stream.sorted().toList()) {
        String name = file.getFileName().toString();
        if (GITKEEP.equals(name) || !Files.isRegularFile(file)) {
          continue;
        }
        String ext = extensionOf(name);
        if (!ALLOWED_EXT.contains(ext)) {
          continue;
        }
        String text = Files.readString(file, StandardCharsets.UTF_8);
        List<String> pieces = chunker.chunk(text);
        String display = name.replaceFirst("^\\d+-", "");
        int offset = 0;
        for (int i = 0; i < pieces.size(); i++) {
          String piece = pieces.get(i);
          String id = source + ":" + name + "#" + i;
          out.add(new ChunkRecord(id, name, display, source, piece, offset));
          offset += piece.length();
        }
      }
    }
  }

  private static String extensionOf(String name) {
    int i = name.lastIndexOf('.');
    return i >= 0 ? name.substring(i).toLowerCase() : "";
  }
}
