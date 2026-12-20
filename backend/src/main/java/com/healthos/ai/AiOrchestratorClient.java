package com.healthos.ai;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

import java.util.Map;

@Service
public class AiOrchestratorClient {
    private final RestClient restClient;
    private final String internalToken;

    public AiOrchestratorClient(
            @Value("${healthos.ai.base-url}") String baseUrl,
            @Value("${healthos.ai.internal-token}") String internalToken
    ) {
        this.restClient = RestClient.builder().baseUrl(baseUrl).build();
        this.internalToken = internalToken;
    }

    public Map<String, Object> postInternal(String path, Object payload) {
        return restClient.post()
                .uri(path)
                .header("X-Internal-Token", internalToken)
                .contentType(MediaType.APPLICATION_JSON)
                .body(payload)
                .retrieve()
                .body(new ParameterizedTypeReference<>() {});
    }
}
