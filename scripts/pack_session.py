#!/usr/bin/env python3
"""Pack an Antigravity conversation (session) into a shareable zip on the Desktop.

Usage:
    python3 pack_session.py [--id CONVERSATION_ID] [--out DIR] [--name NAME]
                            [--no-redact] [--no-thinking] [--no-tool-output]

Without --id, the most recently modified conversation under
~/.gemini/antigravity/brain is packed (that is the one you're talking in).
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

BRAIN = Path(os.environ.get("AGY_BRAIN_DIR", Path.home() / ".gemini/antigravity/brain"))

SECRET_PATTERNS = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "gh*_***REDACTED***"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "github_pat_***REDACTED***"),
    (re.compile(r"sk-[A-Za-z0-9_\-]{20,}"), "sk-***REDACTED***"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AKIA***REDACTED***"),
    (re.compile(r"AIza[0-9A-Za-z_\-]{30,}"), "AIza***REDACTED***"),
    (re.compile(r"xox[abprs]-[A-Za-z0-9\-]{10,}"), "xox*-***REDACTED***"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]{20,}"), r"\1***REDACTED***"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----"),
     "-----PRIVATE KEY REDACTED-----"),
    (re.compile(r"(?i)((?:api[_-]?key|secret|password|passwd|token)\s*[\"']?\s*[:=]\s*[\"']?)[^\s\"',}]{8,}"),
     r"\1***REDACTED***"),
]
TEXT_EXT = {".md", ".txt", ".json", ".jsonl", ".py", ".js", ".ts", ".html", ".css",
            ".yaml", ".yml", ".toml", ".csv", ".sh", ".log", ".xml", ".svg"}


def redact(text: str) -> str:
    for pat, rep in SECRET_PATTERNS:
        text = pat.sub(rep, text)
    return text


def find_conversation(conv_id: str | None) -> Path:
    if conv_id:
        p = BRAIN / conv_id
        if not p.is_dir():
            sys.exit(f"Conversation not found: {p}")
        return p
    cands = [d for d in BRAIN.iterdir() if d.is_dir() and (d / ".system_generated").exists()]
    if not cands:
        sys.exit(f"No conversations found under {BRAIN}")

    def mtime(d: Path) -> float:
        t = d / ".system_generated/logs/transcript_full.jsonl"
        return (t if t.exists() else d).stat().st_mtime

    return max(cands, key=mtime)


def load_steps(conv: Path) -> list[dict]:
    logs = conv / ".system_generated/logs"
    for name in ("transcript_full.jsonl", "transcript.jsonl"):
        f = logs / name
        if f.exists():
            out = []
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
            return out
    return []


USER_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)


def fence(text: str, lang: str = "") -> str:
    ticks = "```"
    while ticks in text:
        ticks += "`"
    return f"{ticks}{lang}\n{text}\n{ticks}"


def render_markdown(steps: list[dict], conv_id: str, thinking: bool, tool_output: bool) -> str:
    lines = [f"# Session `{conv_id}`", "",
             f"_Packed at {datetime.now():%Y-%m-%d %H:%M:%S}_ · {len(steps)} steps", ""]
    for s in steps:
        typ, ts = s.get("type", ""), s.get("created_at", "")
        if typ == "USER_INPUT":
            content = s.get("content", "")
            m = USER_RE.search(content)
            lines += ["---", f"## 🧑 User  <sub>{ts}</sub>", "", (m.group(1) if m else content).strip(), ""]
        elif typ == "PLANNER_RESPONSE":
            lines += [f"### 🤖 Agent  <sub>{ts}</sub>", ""]
            if thinking and s.get("thinking"):
                lines += ["<details><summary>💭 thinking</summary>", "", s["thinking"].strip(), "", "</details>", ""]
            if s.get("content"):
                lines += [s["content"].strip(), ""]
            for tc in s.get("tool_calls") or []:
                args = json.dumps(tc.get("args", {}), ensure_ascii=False, indent=2)
                lines += [f"🔧 **{tc.get('name', 'tool')}**", "", fence(args, "json"), ""]
        else:
            content = s.get("content", "")
            if tool_output and content:
                if len(content) > 6000:
                    content = content[:6000] + f"\n… [truncated, {len(content)} chars total]"
                lines += ["<details><summary>📤 tool output</summary>", "", fence(content), "", "</details>", ""]
    return "\n".join(lines)


def guess_title(steps: list[dict]) -> str:
    for s in steps:
        if s.get("type") == "USER_INPUT":
            m = USER_RE.search(s.get("content", ""))
            text = (m.group(1) if m else s.get("content", "")).strip()
            text = re.sub(r"[\\/:*?\"<>|\s]+", "-", text)[:24].strip("-")
            if text:
                return text
    return "session"


def copy_tree(src: Path, dst: Path, do_redact: bool) -> None:
    for p in src.rglob("*"):
        rel = p.relative_to(src)
        if any(part in {"browser_sandbox"} for part in rel.parts):
            continue
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if do_redact and p.suffix.lower() in TEXT_EXT and p.stat().st_size < 50_000_000:
            try:
                target.write_text(redact(p.read_text(encoding="utf-8")), encoding="utf-8")
                continue
            except UnicodeDecodeError:
                pass
        shutil.copy2(p, target)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", help="conversation id (default: most recent)")
    ap.add_argument("--out", default=str(Path.home() / "Desktop"), help="output dir (default: ~/Desktop)")
    ap.add_argument("--name", help="zip base name (default: auto)")
    ap.add_argument("--no-redact", action="store_true", help="keep secrets as-is (NOT recommended)")
    ap.add_argument("--no-thinking", action="store_true", help="omit agent thinking from session.md")
    ap.add_argument("--no-tool-output", action="store_true", help="omit tool outputs from session.md")
    a = ap.parse_args()

    conv = find_conversation(a.id)
    steps = load_steps(conv)
    do_redact = not a.no_redact
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = a.name or f"session-{guess_title(steps)}-{stamp}"
    out_dir = Path(a.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{base}.zip"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / base
        root.mkdir()
        md = render_markdown(steps, conv.name, not a.no_thinking, not a.no_tool_output)
        (root / "session.md").write_text(redact(md) if do_redact else md, encoding="utf-8")
        copy_tree(conv, root / "raw", do_redact)
        (root / "README.txt").write_text(
            f"Antigravity session export\n"
            f"conversation_id: {conv.name}\nsteps: {len(steps)}\npacked_at: {stamp}\n"
            f"redacted: {do_redact}\n\n"
            f"session.md  -> human-readable transcript (open in any Markdown viewer)\n"
            f"raw/        -> original conversation folder (artifacts, scratch, logs/transcript*.jsonl)\n",
            encoding="utf-8")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(root.rglob("*")):
                z.write(p, p.relative_to(root.parent))

    size = zip_path.stat().st_size
    print(json.dumps({"ok": True, "zip": str(zip_path), "conversation_id": conv.name,
                      "steps": len(steps), "bytes": size, "redacted": do_redact}, ensure_ascii=False))


if __name__ == "__main__":
    main()
