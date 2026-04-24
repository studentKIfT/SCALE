from sqlalchemy import text
from src.orchestrator.db.session import db_session

def ping_db() -> bool:
    try:
        with db_session() as s:
            s.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
