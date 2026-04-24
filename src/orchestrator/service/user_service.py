from sqlalchemy.exc import IntegrityError

from src.orchestrator.db.session import db_transaction, db_session
from src.orchestrator.db.models.models import UserAccount, UserPreference
from src.orchestrator.service.errors import Conflict, NotFound, Validation


def create_user(email: str, password_hash: str, role: str = "user"):
    email = (email or "").strip()
    if not email:
        raise Validation("email is required")

    if role not in ("user", "admin"):
        raise Validation("invalid role")

    with db_transaction() as s:
        user = UserAccount(email=email, password_hash=password_hash, role=role)
        s.add(user)

        try:
            s.flush()
        except IntegrityError:
            raise Conflict("email already exists")

        pref = UserPreference(user_id=user.user_id, settings_json={})
        s.add(pref)

        return user.user_id


def get_user_by_email(email: str):
    email = (email or "").strip()
    if not email:
        raise Validation("email is required")

    with db_session() as s:
        user = s.query(UserAccount).filter(UserAccount.email == email).first()
        if user is None:
            raise NotFound("user not found")
        return user
