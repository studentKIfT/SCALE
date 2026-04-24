-- LLM provider API keys managed via the admin UI
CREATE TABLE llm_api_key (
    provider    text        PRIMARY KEY,          -- 'openai' | 'anthropic' | 'gemini' | 'perplexity'
    api_key     text        NOT NULL,
    updated_at  timestamptz NOT NULL DEFAULT now()
);
