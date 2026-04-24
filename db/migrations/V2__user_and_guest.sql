ALTER TABLE user_account
    ADD COLUMN username           citext,
    ADD COLUMN profile_image_path text;

ALTER TABLE user_account
    ADD CONSTRAINT user_account_username_not_blank
        CHECK (username IS NULL OR btrim(username::text) <> '');

ALTER TABLE user_account
    ADD CONSTRAINT user_account_profile_image_path_not_blank
        CHECK (profile_image_path IS NULL OR btrim(profile_image_path) <> '');

ALTER TABLE user_account
    ADD CONSTRAINT user_account_username_unique UNIQUE (username);

ALTER TABLE chat_session
    ADD COLUMN guest_session_id uuid;

CREATE INDEX chat_session_guest_not_deleted_idx
    ON chat_session (guest_session_id)
    WHERE guest_session_id IS NOT NULL AND deleted_at IS NULL;

ALTER TABLE chat_session
    ADD CONSTRAINT chat_session_user_or_guest_required
        CHECK (user_id IS NOT NULL OR guest_session_id IS NOT NULL);