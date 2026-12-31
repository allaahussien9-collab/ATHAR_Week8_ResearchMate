from pathlib import Path
from uuid import uuid4

from agents import SQLiteSession


DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATA_DIR / "researchmate_sessions.db"


def create_session(session_id: str | None = None) -> SQLiteSession:
    return SQLiteSession(
        session_id or uuid4().hex,
        str(DATABASE_PATH),
    )