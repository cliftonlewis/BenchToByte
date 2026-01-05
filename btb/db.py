from typing import Optional
from datetime import datetime
from sqlmodel import Field, SQLModel, create_engine, Session as SQLSession
from pathlib import Path
import os

# --- Schema ---

class Session(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: Optional[str] = None
    start_time: datetime = Field(default_factory=datetime.now)
    end_time: Optional[datetime] = None

class CommandLine(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.id")
    command: str
    working_directory: str
    start_time: datetime = Field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    exit_code: Optional[int] = None

class OutputChunk(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    command_id: int = Field(foreign_key="commandline.id")
    content: str
    stream: str # "stdout" or "stderr"
    timestamp: datetime = Field(default_factory=datetime.now)

class Note(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="session.id")
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)

# --- Dynamic DB Resolution ---

def get_engine(db_path: Path | str = None):
    """
    Returns a SQLModel engine.
    If db_path is provided, uses it.
    If 'BTB_DB_PATH' env var is set, uses it.
    Otherwise, resolves by walking up directories.
    """
    if not db_path:
        db_path = os.environ.get("BTB_DB_PATH")
    
    if not db_path:
        # Walk up the directory tree to find .btb.db
        current = Path.cwd()
        root = Path(current.anchor)
        while current != root:
            check = current / ".btb.db"
            if check.exists():
                db_path = check
                break
            current = current.parent
        
        # Fallback to Global location if not found locally
        if not db_path:
            db_path = Path.home() / ".bench_to_byte" / "btb.db"

    return create_engine(f"sqlite:///{db_path}")

def init_db(local: bool = False):
    """
    Initialises the database.
    
    If local=True, creates .btb.db in the specific current working directory (CWD).
    Otherwise, creates it at the Global location in the user's home folder.
    """
    if local:
        target = Path.cwd() / ".btb.db"
        print(f"[BenchToByte] Initialising LOCAL project database at {target}")
    else:
        app_dir = Path.home() / ".bench_to_byte"
        app_dir.mkdir(exist_ok=True)
        target = app_dir / "btb.db"
        print(f"[BenchToByte] Initialising GLOBAL database at {target}")

    engine = create_engine(f"sqlite:///{target}")
    SQLModel.metadata.create_all(engine)
    return target
