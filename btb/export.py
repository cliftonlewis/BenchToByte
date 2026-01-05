from sqlmodel import select, Session as SQLSession
from btb.db import get_engine, Session, CommandLine, OutputChunk, Note
from datetime import datetime, timedelta, date
from pathlib import Path
import re

def strip_ansi(text):
    return re.sub(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])', '', text)

def export_daily(output_path: str = "daily_log.md"):
    """Exports all sessions started today."""
    engine = get_engine()
    today = date.today()
    export_time = datetime.now()
    
    with SQLSession(engine) as db:
        sessions = db.exec(select(Session).where(Session.start_time >= datetime(today.year, today.month, today.day))).all()
        
        if not sessions:
            print("[BenchToByte] No sessions found for today.")
            return

        mode = "a" if Path(output_path).exists() else "w"
        
        # Check for previous entry
        previous_info = "None (New File)"
        if mode == "a":
            previous_info = "Unknown (Appended)"
            # Quick check of last line?
            try:
                with open(output_path, "r") as f:
                    lines = f.readlines()
                    # simplistic check for last export header
                    for line in reversed(lines):
                        if line.startswith("**Exported at**"):
                            previous_info = line.strip().replace("**Exported at**: ", "")
                            break
            except: pass


        with open(output_path, mode) as f:
            f.write(f"\n# 📅 Daily Log Entry: {today}\n")
            f.write(f"**Exported at**: {export_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Previous Log Entry**: {previous_info}\n")
            f.write("-" * 40 + "\n\n")

            for s in sessions:
                f.write(f"## Session {s.id}: {s.name}\n")
                f.write(f"**Start Time**: {s.start_time.strftime('%H:%M')}\n\n")
                
                # Fetch notes
                notes = db.exec(select(Note).where(Note.session_id == s.id)).all()
                if notes:
                    f.write("### 📝 Notes\n")
                    for n in notes:
                        f.write(f"- **{n.timestamp.strftime('%H:%M')}**: {n.content}\n")
                
                # Fetch Commands
                cmds = db.exec(select(CommandLine).where(CommandLine.session_id == s.id).where(CommandLine.command != "(Whole Session Shell)")).all()
                if cmds:
                    f.write("\n### ⌨️ Commands\n")
                    for c in cmds:
                        f.write(f"- `{c.command}` (Exit: {c.exit_code})\n")
                
                f.write("\n" + ("=" * 20) + "\n\n")
                
        print(f"[BenchToByte] Daily progress appended to {output_path}")

def export_notebook(session_id: int, output_path: str = None, commands_only: bool = False):
    engine = get_engine() # Dynamic resolution
    
    with SQLSession(engine) as db:
        session = db.get(Session, session_id)
        if not session:
            print("Session not found.")
            # Before quitting, print where we looked?
            # print(f"Checked database: {engine.url}")
            return

        # Fetch Semantic Commands
        cmds = db.exec(
            select(CommandLine)
            .where(CommandLine.session_id == session_id)
            .where(CommandLine.command != "(Whole Session Shell)")
            .order_by(CommandLine.start_time)
        ).all()

        # Fetch Notes
        notes = db.exec(select(Note).where(Note.session_id == session_id)).all()
        
        # Merge Timeline
        timeline = []
        for c in cmds: timeline.append({"type": "cmd", "obj": c, "time": c.start_time})
        for n in notes: timeline.append({"type": "note", "obj": n, "time": n.timestamp})
        timeline.sort(key=lambda x: x["time"])
        
        # Base CMD for raw output
        base_cmd = db.exec(
            select(CommandLine)
            .where(CommandLine.session_id == session_id)
            .where(CommandLine.command == "(Whole Session Shell)")
        ).first()

        # Build Markdown
        md = [f"# Notebook: {session.name}\n**Date**: {session.start_time.strftime('%Y-%m-%d %H:%M')}\n\n---\n"]
        
        for item in timeline:
            if item["type"] == "note":
                md.append(f"\n> ### 📝 Note\n> {item['obj'].content}\n")
            elif item["type"] == "cmd":
                c = item["obj"]
                md.append(f"\n### `$ {c.command}`\n")
                
                if not commands_only:
                    # Fetch output slice
                    end = c.end_time or datetime.now()
                    chunks = db.exec(
                        select(OutputChunk)
                        .where(OutputChunk.command_id == base_cmd.id)
                        .where(OutputChunk.timestamp >= c.start_time)
                        .where(OutputChunk.timestamp <= end + timedelta(seconds=0.5))
                        .order_by(OutputChunk.timestamp)
                    ).all()
                    
                    if chunks:
                        txt = strip_ansi("".join([x.content for x in chunks])).strip()
                        if txt:
                            md.append(f"```bash\n{txt}\n```\n")

        filename = output_path or f"notebook_{session_id}.md"
        with open(filename, "w") as f:
            f.write("".join(md))
        print(f"[BenchToByte] Exported to {filename}")
