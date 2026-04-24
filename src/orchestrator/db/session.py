from contextlib import contextmanager
from sqlalchemy.orm import sessionmaker
from .engine import engine

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


@contextmanager
def db_session():
    """
    For read-only or simple operations.
    No explicit commit/rollback (no transaction is started here).
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def db_transaction():
    """
    Write operations with automatic transaction management:
    - if an exception is raised inside -> ROLLBACK (nothing is written)
    - if everything succeeds -> COMMIT
    """
    session = SessionLocal()
    try:
        with session.begin(): 
            yield session
    finally:
        session.close()
