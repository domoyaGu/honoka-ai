package com.honoka.api.config;

import com.honoka.api.llm.LlmProperties;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Configuration;

@Configuration
@EnableConfigurationProperties({HonokaProperties.class, LlmProperties.class})
public class AppConfig {}
