from __future__ import annotations
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from sqlalchemy import select



from .session import db_session, db_transaction
from .models.models import (
    EmailVerificationToken,
    ResetToken,
    UserAccount,
    UserPreference,
)


class UserRepository:
    """User account + preferences + reset-token operations."""

    # ------------------------- helpers -------------------------

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _to_uuid(value: Any) -> Optional[uuid.UUID]:
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value
        if isinstance(value, str) and value.startswith("guest_"):
            value = value[len("guest_"):]
        if isinstance(value, str):
            return uuid.UUID(value)
        raise TypeError(f"Expected UUID or str, got {type(value)}")


    # ------------------------- CRUD -------------------------

    def create_user(self, email: str, username: str, password_hash: str, role: str = "user") -> UserAccount:
        """Create a new user + default preferences."""
        email = (email or "").strip()
        username = (username or "").strip()
        if not email or not username or not password_hash:
            raise ValueError("email, username and password_hash are required")
        if role not in ("user", "admin"):
            raise ValueError("role must be 'user' or 'admin'")

        with db_transaction() as s:
            user = UserAccount(email=email, username=username, password_hash=password_hash, role=role)
            s.add(user)
            s.flush()  # raises IntegrityError on duplicates

            pref = UserPreference(user_id=user.user_id, theme="auto", llm_model="default", settings_json={})
            s.add(pref)
            s.flush()
            return user

    def set_admin(self, uuid_: uuid.UUID) -> None:
        user_id = self._to_uuid(uuid_)
        with db_transaction() as s:
            user = s.get(UserAccount, user_id)
            if user is None:
                return
            user.role = "admin"
            s.flush()

    def strip_admin(self, uuid_: uuid.UUID) -> None:
        user_id = self._to_uuid(uuid_)
        with db_transaction() as s:
            user = s.get(UserAccount, user_id)
            if user is None:
                return
            user.role = "user"
            s.flush()

    def list_admins(self) -> list[UserAccount]:
        """Return all users with role='admin'."""
        with db_session() as s:
            return s.execute(
                select(UserAccount).where(UserAccount.role == "admin")
            ).scalars().all()

    def get_query(self, *, email=None, username=None, uuid=None) -> Optional[UserAccount]:
        """Fetch a user by email, username or uuid."""
        if email is None and username is None and uuid is None:
            raise ValueError("Provide exactly one of: email, username, uuid")

        with db_session() as s:
            if email:
                return s.execute(select(UserAccount).where(UserAccount.email == email)).scalars().first()
            if username:
                return s.execute(select(UserAccount).where(UserAccount.username == username)).scalars().first()
            uid = self._to_uuid(uuid)
            return s.get(UserAccount, uid)

    def update_user_data(self, user_id: uuid.UUID, *, email=None, username=None, password_hash=None) -> None:
        """Immediately commit updates to user fields."""
        uid = self._to_uuid(user_id)
        with db_transaction() as s:
            user = s.get(UserAccount, uid)
            if user is None:
                return
            if email is not None:
                user.email = (email or "").strip()
            if username is not None:
                user.username = (username or "").strip()
            if password_hash is not None:
                user.password_hash = password_hash
            s.flush()  # raises IntegrityError on constraint violations

    def update_last_login(self, user_id: uuid.UUID) -> None:
        uid = self._to_uuid(user_id)
        with db_transaction() as s:
            user = s.get(UserAccount, uid)
            if user is None:
                return
            user.last_login_at = self._now()
            s.flush()

    def get_preferences(self, user_id: uuid.UUID) -> UserPreference:
        """Fetch preferences; create defaults if missing."""
        uid = self._to_uuid(user_id)
        with db_transaction() as s:
            pref = s.get(UserPreference, uid)
            if pref is None:
                pref = UserPreference(user_id=uid, theme="auto", llm_model="default", settings_json={})
                s.add(pref)
                s.flush()
            return pref

    def update_preferences(self, user_id: uuid.UUID, updates: Dict[str, Any]) -> UserPreference:
        """Immediately commit updates to user preferences."""
        uid = self._to_uuid(user_id)
        with db_transaction() as s:
            pref = s.get(UserPreference, uid)
            if pref is None:
                pref = UserPreference(user_id=uid, theme="auto", llm_model="default", settings_json={})
                s.add(pref)
                s.flush()

            updates = updates or {}
            if "theme" in updates:
                pref.theme = updates.get("theme")
            if "llm_model" in updates:
                pref.llm_model = updates.get("llm_model")
            if "settings_json" in updates:
                pref.settings_json = updates.get("settings_json") or {}
            pref.updated_at = self._now()
            s.flush()
            return pref

    def create_reset_token(self, user_id: uuid.UUID) -> str:
        uid = self._to_uuid(user_id)
        with db_transaction() as s:
            user = s.get(UserAccount, uid)
            if user is None:
                raise ValueError("User not found")
            code = f"{secrets.randbelow(1_000_000):06d}"
            token_hash = hashlib.sha256(f"{user.email}:{code}".encode()).hexdigest()
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
            tok = ResetToken(user_id=uid, token_hash=token_hash, expires_at=expires_at)
            s.add(tok)
            s.flush()
        return code

    def consume_reset_token(self, email: str, code: str) -> Optional[UserAccount]:
        """Verify the 6-digit code for the given email, mark it used, and return the user (or None)."""
        if not email or not code:
            return None
        token_hash = hashlib.sha256(f"{email}:{code}".encode()).hexdigest()
        now = self._now()
        with db_transaction() as s:
            tok = (
                s.execute(
                    select(ResetToken).where(
                        ResetToken.token_hash == token_hash,
                        ResetToken.used_at.is_(None),
                        ResetToken.expires_at > now,
                    )
                )
                .scalars()
                .first()
            )
            if tok is None:
                return None
            tok.used_at = now
            s.flush()
            return s.get(UserAccount, tok.user_id)

    # ------------------------- email verification -------------------------

    def create_verification_token(self, user_id: uuid.UUID) -> str:
        """Generate a 6-digit code, store its hash keyed by email, return the code."""
        uid = self._to_uuid(user_id)
        with db_transaction() as s:
            user = s.get(UserAccount, uid)
            if user is None:
                raise ValueError("User not found")
            code = f"{secrets.randbelow(1_000_000):06d}"
            token_hash = hashlib.sha256(f"{user.email}:{code}".encode()).hexdigest()
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=60)
            tok = EmailVerificationToken(user_id=uid, token_hash=token_hash, expires_at=expires_at)
            s.add(tok)
            s.flush()
        return code

    def consume_verification_token(self, email: str, code: str) -> Optional[UserAccount]:
        """Verify the 6-digit code for the given email, mark it used, and return the user (or None)."""
        if not email or not code:
            return None
        token_hash = hashlib.sha256(f"{email}:{code}".encode()).hexdigest()
        now = self._now()
        with db_transaction() as s:
            tok = (
                s.execute(
                    select(EmailVerificationToken).where(
                        EmailVerificationToken.token_hash == token_hash,
                        EmailVerificationToken.used_at.is_(None),
                        EmailVerificationToken.expires_at > now,
                    )
                )
                .scalars()
                .first()
            )
            if tok is None:
                return None
            tok.used_at = now
            s.flush()
            return s.get(UserAccount, tok.user_id)

    def activate_user(self, user_id: uuid.UUID) -> None:
        uid = self._to_uuid(user_id)
        with db_transaction() as s:
            user = s.get(UserAccount, uid)
            if user is None:
                return
            user.is_activated = True
            print("VERIFICATED")
            s.flush()

