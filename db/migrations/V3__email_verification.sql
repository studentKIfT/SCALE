-- Add activation flag to user_account
ALTER TABLE user_account
    ADD COLUMN is_activated BOOLEAN NOT NULL DEFAULT FALSE;

-- Email verification tokens table
CREATE TABLE email_verification_token (
    token_id    uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     uuid        NOT NULL REFERENCES user_account(user_id) ON DELETE CASCADE,
    token_hash  text        NOT NULL UNIQUE,
    expires_at  timestamptz NOT NULL,
    used_at     timestamptz,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX email_verification_token_user_id_idx    ON email_verification_token (user_id);
CREATE INDEX email_verification_token_expires_at_idx ON email_verification_token (expires_at);
