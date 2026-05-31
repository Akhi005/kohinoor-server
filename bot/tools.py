"""Owner-only device tools: SAFE, sandboxed file access + task running.

Every path is resolved and checked to live inside one of config.tools.allowed_dirs.
Anything outside is rejected — this is the "limited access" guarantee.
"""
import subprocess
from pathlib import Path

from .paths import load_config, expand
from . import storage


class ToolError(Exception):
    pass


def allowed_roots() -> list:
    cfg = load_config()
    roots = []
    for d in cfg["tools"]["allowed_dirs"]:
        p = expand(d)
        p.mkdir(parents=True, exist_ok=True)  # auto-create so it always exists
        roots.append(p)
    return roots


def _resolve_safe(path: str) -> Path:
    """Resolve `path` and ensure it is within an allowed root."""
    roots = allowed_roots()
    # Relative paths are treated as relative to the first allowed root.
    p = Path(path)
    target = expand(str(p)) if (p.is_absolute() or str(p).startswith("~")) else (roots[0] / p).resolve()
    for root in roots:
        try:
            target.relative_to(root)
            return target
        except ValueError:
            continue
    raise ToolError(f"Access denied: '{path}' is outside the allowed folders.")


def list_dir(path: str = "") -> dict:
    target = _resolve_safe(path) if path else allowed_roots()[0]
    if not target.exists():
        raise ToolError(f"Not found: {target}")
    if not target.is_dir():
        raise ToolError(f"Not a directory: {target}")
    items = []
    for child in sorted(target.iterdir(), key=lambda c: (c.is_file(), c.name.lower())):
        items.append({
            "name": child.name,
            "type": "dir" if child.is_dir() else "file",
            "size": child.stat().st_size if child.is_file() else None,
        })
    return {"path": str(target), "items": items}


def read_file(path: str) -> dict:
    cfg = load_config()
    target = _resolve_safe(path)
    if not target.is_file():
        raise ToolError(f"Not a file: {target}")
    limit = cfg["tools"]["max_read_bytes"]
    data = target.read_bytes()[:limit]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ToolError("File is not UTF-8 text (binary files not shown).")
    return {"path": str(target), "content": text, "truncated": len(target.read_bytes()) > limit}


def write_file(path: str, content: str) -> dict:
    cfg = load_config()
    if not cfg["tools"].get("allow_write", False):
        raise ToolError("Writing is disabled in config (tools.allow_write = false).")
    target = _resolve_safe(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return {"path": str(target), "bytes": len(content.encode("utf-8"))}


def delete_path(path: str) -> dict:
    target = _resolve_safe(path)
    if target.is_dir():
        raise ToolError("Refusing to delete a directory (safety). Delete files only.")
    if not target.exists():
        raise ToolError(f"Not found: {target}")
    target.unlink()
    return {"deleted": str(target)}


def run_task(task_id: int) -> dict:
    """Run the shell commands stored in a scheduled task."""
    task = next((t for t in storage.list_tasks() if t["id"] == task_id), None)
    if not task:
        raise ToolError(f"No task with id {task_id}")
    results = []
    ok = True
    for cmd in task["commands"]:
        proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            ok = False
        results.append({
            "cmd": cmd, "code": proc.returncode,
            "out": proc.stdout[-2000:], "err": proc.stderr[-2000:],
        })
    storage.record_run(task_id, "ok" if ok else "error")
    return {"task_id": task_id, "ok": ok, "results": results}
