import typer
from btb.db import init_db, get_engine, Session, Note, CommandLine
from btb.recorder import start_recorder
from btb.export import export_notebook
from sqlmodel import Session as SQLSession, select
from pathlib import Path
import os
import json
from datetime import datetime

app = typer.Typer(name="BenchToByte", help="A clean, straightforward lab notebook.")

@app.command()
def init(global_db: bool = typer.Option(False, "--global", "-g", help="Create DB in user home instead of current project")):
    """Initialise the database (Defaults to Local Project DB)."""
    # Invert logic: default is local (True), unless --global is passed
    init_db(local=not global_db)

@app.command("list")
def list_sessions():
    """List all recorded sessions (IDs, Dates, Names)."""
    from btb.db import get_engine, Session
    from sqlmodel import select
    from rich.console import Console
    from rich.table import Table

    engine = get_engine()
    with SQLSession(engine) as db:
        sessions = db.exec(select(Session).order_by(Session.id)).all()
    
    if not sessions:
        print("[BenchToByte] No sessions found.")
        return

    table = Table(title="BenchToByte Sessions")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Date", style="magenta")
    table.add_column("Name", style="green")

    for s in sessions:
        table.add_row(str(s.id), s.start_time.strftime("%Y-%m-%d %H:%M"), s.name)

    console = Console()
    console.print(table)


@app.command()
def session(name: str = typer.Option(None, help="Session name")):
    """Start recording a new session."""
    # Recorder will resolve DB automatically
    start_recorder(name)

@app.command()
def note(content: str):
    """Add a note to the current session."""
    engine = get_engine()
    with SQLSession(engine) as db:
        # Simplistic: attach to latest session
        s = db.exec(select(Session).order_by(Session.start_time.desc())).first()
        if s:
            db.add(Note(session_id=s.id, content=content))
            db.commit()
            print("[BenchToByte] Note added.")
        else:
            print("[BenchToByte] No session found in this database.")

@app.command()
def export(
    session_id: int = typer.Argument(..., help="The ID of the session to export (e.g. '1')"), 
    output: str = typer.Option(None, help="Output filename"),
    commands_only: bool = typer.Option(False, "--commands-only", "-c", help="Only export commands and notes, skipping output")
):
    """Export a specific session to Markdown."""
    export_notebook(session_id, output, commands_only)

@app.command()
def daily(output: str = typer.Option("daily_log.md", "--output", "-o")):
    """
    Export all sessions from TODAY into a single summary file.
    Does not overwrite; appends to the file if it exists.
    """
    from btb.export import export_daily
    export_daily(output)

@app.command()
def snapshot(message: str = typer.Option("Snapshot", "--message", "-m", help="Commit message")):
    """
    Git Snapshot: Initialise (if needed), Add, and Commit all changes.
    """
    import subprocess
    
    # Check if git is initialised
    if not (Path.cwd() / ".git").exists():
        typer.confirm("Git is not initialised here. Initialise now?", abort=True)
        subprocess.run(["git", "init"], check=True)
        print("[BenchToByte] Git repo initialised.")

    # Add and Commit
    try:
        subprocess.run(["git", "add", "."], check=True)
        # Check if there are changes to commit
        status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
        if not status.stdout.strip():
            print("[BenchToByte] No changes to commit.")
            return

        subprocess.run(["git", "commit", "-m", f"[BTB] {message}"], check=True)
        print(f"[BenchToByte] Snapshot created: '{message}'")
    except subprocess.CalledProcessError as e:
        print(f"[Error] Git command failed: {e}")

# --- Internal Hooks (Must use BTB_DB_PATH from environment) ---
@app.command(hidden=True)
def hook_preexec(cmd: str):
    sid = os.environ.get("BTB_SESSION_ID")
    if not sid: return
    
    # Hooks MUST use the engine injected by the parent session
    # get_engine automatically picks up BTB_DB_PATH env var
    engine = get_engine()
    
    with SQLSession(engine) as db:
        c = CommandLine(session_id=int(sid), command=cmd, working_directory=os.getcwd())
        db.add(c)
        db.commit()
        db.refresh(c)
        # Save state
        p = Path.home() / ".bench_to_byte" / "sessions" / sid / "state.json"
        p.parent.mkdir(parents=True, exist_ok=True) # Ensure dir exists
        with open(p, "w") as f: json.dump({"cid": c.id}, f)

@app.command(hidden=True)
def hook_precmd(code: int):
    sid = os.environ.get("BTB_SESSION_ID")
    if not sid: return
    
    engine = get_engine()
    p = Path.home() / ".bench_to_byte" / "sessions" / sid / "state.json"
    if p.exists():
        with open(p) as f: cid = json.load(f).get("cid")
        with SQLSession(engine) as db:
            c = db.get(CommandLine, cid)
            if c:
                c.end_time = datetime.now()
                c.exit_code = code
                db.add(c)
                db.commit()

if __name__ == "__main__":
    app()
