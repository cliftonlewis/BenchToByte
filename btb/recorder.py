import os
import pty
import select
import sys
import termios
import tty
from datetime import datetime
from sqlmodel import Session as SQLSession
from btb.db import get_engine, Session, CommandLine, OutputChunk
from pathlib import Path

def start_recorder(name: str | None, db_path: Path = None):
    # 1. Resolve Engine
    # If explicit path isn't given, get_engine locates it (Env -> Local -> Global)
    engine = get_engine(db_path)
    # We must determine the ACTUAL path being utilised to pass to the subprocess
    # Logic: get_engine returns an engine with a url. 
    # Simpler: Use the resolution logic once here to be sure.
    
    if not db_path:
        # Manually resolve again to get string path for Env Var
        # (This duplicates logic slightly but is safer than parsing engine.url)
        path_str = os.environ.get("BTB_DB_PATH")
        if path_str:
            db_path = Path(path_str)
        else:
            current = Path.cwd()
            root = Path(current.anchor)
            found = False
            while current != root:
                check = current / ".btb.db"
                if check.exists():
                    db_path = check
                    found = True
                    break
                current = current.parent
            if not found:
                 db_path = Path.home() / ".bench_to_byte" / "btb.db"
    
    # 2. Create Session
    with SQLSession(engine) as db:
        session = Session(name=name or f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        db.add(session)
        db.commit()
        db.refresh(session)
        session_id = session.id

    print(f"[BenchToByte] Started session: '{session.name}' (ID: {session_id})")
    print(f"[BenchToByte] Database: {db_path}")
    print("Type 'exit' or Ctrl+D to stop.")

    # 3. Create Base "Shell" Command
    with SQLSession(engine) as db:
        base_cmd = CommandLine(
            session_id=session_id, 
            command="(Whole Session Shell)", 
            working_directory=os.getcwd()
        )
        db.add(base_cmd)
        db.commit()
        db.refresh(base_cmd)
        base_cmd_id = base_cmd.id

    # 4. Configure Zsh Hooks
    shell = os.environ.get("SHELL", "/bin/zsh")
    app_dir = Path.home() / ".bench_to_byte"
    session_dir = app_dir / "sessions" / str(session_id)
    session_dir.mkdir(parents=True, exist_ok=True)

    zshrc_content = f"""
export ZDOTDIR=$HOME
[[ -f ~/.zshrc ]] && source ~/.zshrc

autoload -Uz add-zsh-hook
preexec_btb() {{ btb hook-preexec "$1"; }}
precmd_btb() {{ btb hook-precmd "$?"; }}

add-zsh-hook preexec preexec_btb
add-zsh-hook precmd precmd_btb
"""
    with open(session_dir / ".zshrc", "w") as f:
        f.write(zshrc_content)

    env = os.environ.copy()
    env["BTB_SESSION_ID"] = str(session_id)
    env["BTB_DB_PATH"] = str(db_path.absolute()) # CRITICAL: Pass DB path to subprocess
    env["ZDOTDIR"] = str(session_dir)

    # 5. PTY Loop
    try:
        old_tty = termios.tcgetattr(sys.stdin)
    except:
        old_tty = None

    master_fd, slave_fd = pty.openpty()

    try:
        pid = os.fork()
        if pid == 0: # Child
            os.setsid()
            os.dup2(slave_fd, 0)
            os.dup2(slave_fd, 1)
            os.dup2(slave_fd, 2)
            os.close(master_fd)
            os.close(slave_fd)
            os.execle(shell, shell, env)
        else: # Parent
            os.close(slave_fd)
            if old_tty:
                tty.setraw(sys.stdin.fileno())
            
            while True:
                r, w, e = select.select([sys.stdin, master_fd], [], [])
                
                if sys.stdin in r:
                    d = os.read(sys.stdin.fileno(), 10240)
                    if not d: break
                    os.write(master_fd, d)

                if master_fd in r:
                    o = os.read(master_fd, 10240)
                    if not o: break
                    os.write(sys.stdout.fileno(), o)
                    
                    try:
                        text = o.decode('utf-8', errors='replace')
                        with SQLSession(engine) as db:
                            db.add(OutputChunk(command_id=base_cmd_id, content=text, stream="stdout"))
                            db.commit()
                    except: pass

    except OSError as e:
        print(f"Error: {e}")
    finally:
        if old_tty:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_tty)
        
        with SQLSession(engine) as db:
            s = db.get(Session, session_id)
            if s:
                s.end_time = datetime.now()
                db.add(s)
                db.commit()
        print(f"\n[BenchToByte] Session {session_id} finished.")
