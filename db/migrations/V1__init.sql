-- V1__init.sql
-- initial schema
CREATE
EXTENSION IF NOT EXISTS pgcrypto;
CREATE
EXTENSION IF NOT EXISTS citext;

CREATE TABLE user_account
(
    user_id       uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    email         citext      NOT NULL,
    CONSTRAINT user_account_email_unique UNIQUE (email),
    CONSTRAINT user_account_email_not_blank CHECK (btrim(email::text) <> ''),
    password_hash text        NOT NULL,
    CONSTRAINT user_account_password_hash_not_blank CHECK (btrim(password_hash) <> ''),

    role          text        NOT NULL DEFAULT 'user'
        CHECK (role IN ('user', 'admin')),
    created_at    timestamptz NOT NULL DEFAULT now(),
    last_login_at timestamptz NULL
);

CREATE TABLE user_preference
(
    user_id       uuid PRIMARY KEY REFERENCES user_account (user_id) ON DELETE CASCADE,
    theme         text,
    llm_model     text,
    settings_json jsonb       NOT NULL DEFAULT '{}'::jsonb,
    updated_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE reset_token
(
    token_id   uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    user_id    uuid        NOT NULL REFERENCES user_account (user_id) ON DELETE CASCADE,
    token_hash text        NOT NULL,
    CONSTRAINT reset_token_token_hash_not_blank CHECK (btrim(token_hash) <> ''),
    CONSTRAINT reset_token_token_hash_unique UNIQUE (token_hash),
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    used_at    timestamptz,
    CONSTRAINT reset_token_expires_after_created CHECK (expires_at > created_at),
    CONSTRAINT reset_token_used_after_created CHECK (used_at IS NULL OR used_at >= created_at)
);

CREATE INDEX reset_token_user_id_idx ON reset_token (user_id);
CREATE INDEX reset_token_expires_at_idx ON reset_token (expires_at);

CREATE TABLE chat_session
(
    session_id uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    user_id    uuid NULL REFERENCES user_account(user_id) ON DELETE SET NULL,
    title      text,
    CONSTRAINT chat_session_title_not_blank CHECK (title IS NULL OR btrim(title) <> ''),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    deleted_at timestamptz NULL,
    CONSTRAINT chat_session_deleted_after_created CHECK (deleted_at IS NULL OR deleted_at >= created_at),
    CONSTRAINT chat_session_updated_after_created CHECK (updated_at >= created_at)

);

CREATE INDEX chat_session_user_not_deleted_idx ON chat_session (user_id) WHERE deleted_at IS NULL;

CREATE TABLE chat_message
(
    message_id uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    session_id uuid        NOT NULL REFERENCES chat_session (session_id) ON DELETE CASCADE,
    role       text        NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'system')),
    user_text  text        NOT NULL,
    CONSTRAINT chat_message_user_text_not_blank CHECK (btrim(user_text) <> ''),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX chat_message_session_created_idx ON chat_message (session_id, created_at);

CREATE TABLE system_artifact
(
    artifact_id   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    artifact_type text NOT NULL CHECK (btrim(artifact_type) <> ''),
    mime_type     text NOT NULL CHECK (btrim(mime_type) <> ''),
    storage_uri   text NOT NULL CHECK (btrim(storage_uri) <> ''),
    sha256        text NOT NULL CHECK (sha256 ~ '^[0-9a-fA-F]{64}$'
) ,
    size_bytes    bigint NOT NULL CHECK (size_bytes >= 0),
    created_at    timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT system_artifact_sha256_unique UNIQUE (sha256),
    CONSTRAINT system_artifact_storage_uri_unique UNIQUE (storage_uri)
);

CREATE INDEX system_artifact_created_at_idx ON system_artifact (created_at);
CREATE INDEX system_artifact_artifact_type_idx ON system_artifact (artifact_type);
CREATE INDEX system_artifact_mime_type_idx ON system_artifact (mime_type);

CREATE TABLE spice_output
(
    spice_id   uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    message_id uuid        NOT NULL REFERENCES chat_message (message_id) ON DELETE CASCADE,
    spice_text text        NOT NULL CHECK (btrim(spice_text) <> ''),
    status     text        NOT NULL CHECK (btrim(status) <> ''),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX spice_output_message_id_idx ON spice_output (message_id);
CREATE INDEX spice_output_created_at_idx ON spice_output (created_at);

CREATE TABLE validation_report
(
    report_id        uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    spice_id         uuid        NOT NULL REFERENCES spice_output (spice_id) ON DELETE CASCADE,
    is_valid         boolean     NOT NULL,
    simulator_output text        NOT NULL DEFAULT '',
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX validation_report_spice_id_idx ON validation_report (spice_id);
CREATE INDEX validation_report_spice_created_idx ON validation_report (spice_id, created_at DESC);

CREATE TABLE interaction_record
(
    interaction_id        uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    session_id            uuid        NOT NULL REFERENCES chat_session (session_id) ON DELETE CASCADE,
    message_id            uuid        NOT NULL REFERENCES chat_message (message_id) ON DELETE CASCADE,
    spice_id              uuid NULL REFERENCES spice_output (spice_id) ON DELETE SET NULL,
    schematic_artifact_id uuid NULL REFERENCES system_artifact (artifact_id) ON DELETE SET NULL,
    created_at            timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX interaction_record_session_created_idx ON interaction_record (session_id, created_at);
CREATE INDEX interaction_record_message_id_idx ON interaction_record (message_id);
CREATE INDEX interaction_record_spice_id_idx ON interaction_record (spice_id);

CREATE TABLE interaction_artifact
(
    interaction_id uuid NOT NULL REFERENCES interaction_record (interaction_id) ON DELETE CASCADE,
    artifact_id    uuid NOT NULL REFERENCES system_artifact (artifact_id) ON DELETE CASCADE,
    purpose        text,
    PRIMARY KEY (interaction_id, artifact_id)
);

CREATE TABLE prompt_snapshot
(
    snapshot_id uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    spice_id    uuid        NOT NULL REFERENCES spice_output (spice_id) ON DELETE CASCADE,
    prompt_text text        NOT NULL CHECK (btrim(prompt_text) <> ''),
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX prompt_snapshot_spice_id_idx ON prompt_snapshot (spice_id);

CREATE TABLE spice_refinement
(
    refinement_id    uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    new_spice_id     uuid        NOT NULL REFERENCES spice_output (spice_id) ON DELETE CASCADE,
    base_spice_id    uuid NULL REFERENCES spice_output (spice_id) ON DELETE CASCADE,
    instruction_text text,
    created_at       timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT spice_refinement_no_self_ref CHECK (new_spice_id <> base_spice_id)
);

CREATE INDEX spice_refinement_new_spice_id_idx ON spice_refinement (new_spice_id);
CREATE INDEX spice_refinement_base_spice_id_idx ON spice_refinement (base_spice_id);

CREATE TABLE kb_document
(
    document_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name        text NOT NULL CHECK (btrim(name) <> ''),
    source_type text NOT NULL CHECK (source_type IN ('PDF', 'MD', 'TXT')),
    storage_uri text NOT NULL CHECK (btrim(storage_uri) <> ''),
    status      text NOT NULL    DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'ACTIVE', 'DEPRECATED')),
    sha256      text NOT NULL CHECK (sha256 ~ '^[0-9a-fA-F]{64}$'
) ,
    uploaded_by  uuid NOT NULL REFERENCES user_account(user_id) ON DELETE RESTRICT,
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT kb_document_updated_after_created CHECK (updated_at >= created_at),
    CONSTRAINT kb_document_user_sha256_unique UNIQUE (uploaded_by, sha256)
);

CREATE INDEX kb_document_uploaded_by_idx ON kb_document (uploaded_by);
CREATE INDEX kb_document_status_idx ON kb_document (status);
CREATE INDEX kb_document_created_at_idx ON kb_document (created_at);

CREATE TABLE kb_chunk
(
    chunk_id      uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    document_id   uuid        NOT NULL REFERENCES kb_document (document_id) ON DELETE CASCADE,
    chunk_index   int         NOT NULL CHECK (chunk_index >= 0),
    chunk_text    text        NOT NULL CHECK (btrim(chunk_text) <> ''),
    metadata_json jsonb       NOT NULL DEFAULT '{}'::jsonb,
    created_at    timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT kb_chunk_doc_index_unique UNIQUE (document_id, chunk_index)
);

CREATE INDEX kb_chunk_document_idx ON kb_chunk (document_id);
CREATE INDEX kb_chunk_created_at_idx ON kb_chunk (created_at);

CREATE TABLE kb_vector_map
(
    chunk_id        uuid PRIMARY KEY REFERENCES kb_chunk (chunk_id) ON DELETE CASCADE,
    chroma_id       text        NOT NULL CHECK (btrim(chroma_id) <> ''),
    embedding_model text        NOT NULL CHECK (btrim(embedding_model) <> ''),
    embedded_at     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT kb_vector_map_chroma_id_unique UNIQUE (chroma_id)
);

CREATE INDEX kb_vector_map_embedding_model_idx ON kb_vector_map (embedding_model);
CREATE INDEX kb_vector_map_embedded_at_idx ON kb_vector_map (embedded_at);

CREATE TABLE kb_index_job
(
    job_id       uuid PRIMARY KEY     DEFAULT gen_random_uuid(),
    triggered_by uuid        NOT NULL REFERENCES user_account (user_id) ON DELETE RESTRICT,
    job_type     text        NOT NULL CHECK (job_type IN ('INGEST', 'SYNC')),
    status       text        NOT NULL DEFAULT 'RUNNING' CHECK (status IN ('RUNNING', 'DONE', 'FAILED')),
    started_at   timestamptz NOT NULL DEFAULT now(),
    finished_at  timestamptz NULL,
    error_text   text NULL,
    CONSTRAINT kb_index_job_finished_after_started CHECK (finished_at IS NULL OR finished_at >= started_at),
    CONSTRAINT kb_index_job_error_only_when_failed CHECK (status <> 'FAILED' OR (error_text IS NOT NULL AND btrim(error_text) <> ''))
);

CREATE INDEX kb_index_job_triggered_by_idx ON kb_index_job (triggered_by);
CREATE INDEX kb_index_job_status_idx ON kb_index_job (status);
CREATE INDEX kb_index_job_started_at_idx ON kb_index_job (started_at);


