package com.honoka.api;

/**
 * Honoka Java API 入口（第 2 跳：真模型流式等）
 *
 * 选型说明：docs/后端Java选型.md
 */
import com.honoka.api.config.DotEnvLoader;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class HonokaApiApplication {

  public static void main(String[] args) {
    // 先于 Spring 读根 .env，才能解析 OPENAI_* / API_PORT
    DotEnvLoader.loadQuietly();
    SpringApplication.run(HonokaApiApplication.class, args);
  }
}
