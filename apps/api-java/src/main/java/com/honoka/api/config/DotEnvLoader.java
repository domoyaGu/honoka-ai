package com.honoka.api.config;

/**
 * 启动前加载仓库根 `.env` 进环境（仅补未设置的键）。
 *
 * 对应第 2 跳：OPENAI_* 只放根目录 `.env`，禁止写进 yml / 前端。
 * Maven 从仓根执行时 user.dir 多为仓根；也兼容在 apps/api-java 下启动。
 */
import java.io.BufferedReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public final class DotEnvLoader {

  private DotEnvLoader() {}

  public static void loadQuietly() {
    for (Path candidate : candidates()) {
      if (!Files.isRegularFile(candidate)) {
        continue;
      }
      try {
        loadFile(candidate);
        System.out.println("[honoka] loaded env file: " + candidate.toAbsolutePath().normalize());
        return;
      } catch (Exception ex) {
        System.err.println("[honoka] failed to load " + candidate + ": " + ex.getMessage());
      }
    }
  }

  private static List<Path> candidates() {
    Path cwd = Path.of("").toAbsolutePath().normalize();
    List<Path> list = new ArrayList<>();
    list.add(cwd.resolve(".env"));
    list.add(cwd.resolve("../../.env").normalize());
    list.add(cwd.resolve("../.env").normalize());
    return list;
  }

  private static void loadFile(Path file) throws Exception {
    try (BufferedReader reader = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
      String line;
      while ((line = reader.readLine()) != null) {
        String trimmed = line.trim();
        if (trimmed.isEmpty() || trimmed.startsWith("#")) {
          continue;
        }
        int eq = trimmed.indexOf('=');
        if (eq <= 0) {
          continue;
        }
        String key = trimmed.substring(0, eq).trim();
        String value = trimmed.substring(eq + 1).trim();
        if ((value.startsWith("\"") && value.endsWith("\""))
            || (value.startsWith("'") && value.endsWith("'"))) {
          value = value.substring(1, value.length() - 1);
        }
        // 已有环境变量优先（CI / 本机 export）
        if (System.getenv(key) == null && System.getProperty(key) == null) {
          System.setProperty(key, value);
        }
      }
    }
  }
}
