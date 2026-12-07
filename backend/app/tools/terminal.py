import json
import shlex
import socket
import subprocess
import threading
import uuid
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.database.models import RegisteredProject


@dataclass
class ManagedProcess:
    process_id: str
    project_name: str
    command: str
    cwd: str
    proc: subprocess.Popen
    output_lines: deque[str] = field(default_factory=lambda: deque(maxlen=300))


class TerminalManager:
    def __init__(self) -> None:
        self._processes: dict[str, ManagedProcess] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _resolve_project(db: Session, project_name: str) -> Optional[RegisteredProject]:
        query = project_name.strip().lower()
        projects = db.query(RegisteredProject).all()
        for proj in projects:
            if proj.name.lower() == query or query in proj.name.lower():
                return proj
        return None

    def _stream_output(self, managed: ManagedProcess) -> None:
        assert managed.proc.stdout is not None
        for line in iter(managed.proc.stdout.readline, ""):
            if not line:
                break
            managed.output_lines.append(line.rstrip("\r\n"))

    def run_approved_command(
        self, db: Session, project_name: str, command: Optional[str] = None
    ) -> dict[str, Any]:
        proj = self._resolve_project(db, project_name)
        if not proj:
            return {
                "ok": False,
                "verified": False,
                "error": f"Registered project '{project_name}' not found.",
            }

        cwd = Path(proj.path)
        if not cwd.is_dir():
            return {
                "ok": False,
                "verified": False,
                "error": f"Project folder does not exist: {cwd}",
            }

        try:
            approved = json.loads(proj.approved_commands_json or "[]")
        except json.JSONDecodeError:
            approved = []
        if proj.dev_command and proj.dev_command not in approved:
            approved.append(proj.dev_command)

        chosen = (command or proj.dev_command).strip()
        if chosen not in approved:
            return {
                "ok": False,
                "verified": False,
                "error": f"Command '{chosen}' is not in approved commands for '{proj.name}': {approved}",
            }

        proc = subprocess.Popen(
            chosen,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            shell=True,
        )
        process_id = str(uuid.uuid4())[:8]
        managed = ManagedProcess(
            process_id=process_id,
            project_name=proj.name,
            command=chosen,
            cwd=str(cwd),
            proc=proc,
        )
        with self._lock:
            self._processes[process_id] = managed

        t = threading.Thread(target=self._stream_output, args=(managed,), daemon=True)
        t.start()

        running = proc.poll() is None
        return {
            "ok": True,
            "process_id": process_id,
            "pid": proc.pid,
            "project": proj.name,
            "command": chosen,
            "running": running,
            "verified": True,
        }

    def get_terminal_output(self, process_id: str) -> dict[str, Any]:
        with self._lock:
            managed = self._processes.get(process_id)
        if not managed:
            return {"ok": False, "verified": False, "error": f"Process '{process_id}' not found."}

        return {
            "ok": True,
            "process_id": process_id,
            "project": managed.project_name,
            "command": managed.command,
            "running": managed.proc.poll() is None,
            "return_code": managed.proc.poll(),
            "output": list(managed.output_lines),
            "verified": True,
        }

    def check_development_server(
        self, db: Session, project_name: str, port: int = 3000
    ) -> dict[str, Any]:
        proj = self._resolve_project(db, project_name)
        if not proj:
            return {"ok": False, "verified": False, "error": f"Registered project '{project_name}' not found."}

        port_open = False
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.8)
            port_open = s.connect_ex(("127.0.0.1", port)) == 0

        with self._lock:
            active_procs = [
                {
                    "process_id": m.process_id,
                    "command": m.command,
                    "running": m.proc.poll() is None,
                }
                for m in self._processes.values()
                if m.project_name == proj.name
            ]

        return {
            "ok": True,
            "project": proj.name,
            "port": port,
            "port_open": port_open,
            "processes": active_procs,
            "verified": True,
        }

    def stop_process(self, process_id: str) -> dict[str, Any]:
        with self._lock:
            managed = self._processes.get(process_id)
        if not managed:
            return {"ok": False, "error": "Process not found."}
        if managed.proc.poll() is None:
            managed.proc.terminate()
        return {"ok": True, "process_id": process_id}

    def stop_all(self) -> None:
        with self._lock:
            procs = list(self._processes.values())
        for m in procs:
            if m.proc.poll() is None:
                try:
                    m.proc.terminate()
                except Exception:
                    pass


terminal_manager = TerminalManager()
