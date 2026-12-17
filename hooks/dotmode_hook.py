#!/usr/bin/env python3
"""
dotmode_hook.py: Standalone DOTMode enforcement hook (Apache-2.0).
Supports Antigravity 2.0 (SessionStart, PreInvocation, Stop) and Claude Code.
"""
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RT = ROOT / ".runtime"

F_STATE = RT / "dotmode"
F_YESNO = RT / "yesno-mode"
F_EMOJI = RT / "emoji-mode"
F_PICO = RT / "pico-mode"
F_EXEMPT = RT / "dotmode-exempt"

BASE = {".", "?", "!", "..", "...", "X", "X.", "~", ":"}
YESNO = {"✅", "❌", "✅.", "❌."}

DOT_CMD = re.compile(r"^\W*dot[\s\-]*mode[\s,.:;!?\-]*(on|off|enable[d]?|disable[d]?)\b", re.I)
YESNO_CMD = re.compile(r"^\W*yes[\s/\-,]*(?:slash\s*)?no(?:[\s,.\-]*mode)?[\s,.:;!?\-]*(on|off|enable[d]?|disable[d]?)\b", re.I)
EMOJI_CMD = re.compile(r"^\W*emoji(?:[\s,.\-]*mode)?[\s,.:;!?\-]*(on|off|enable[d]?|disable[d]?)\b", re.I)
PICO_CMD = re.compile(r"^\W*(?:pico|micro|5\-?char)(?:[\s,.\-]*mode)?[\s,.:;!?\-]*(on|off|enable[d]?|disable[d]?)\b", re.I)
EXEMPT_RE = re.compile(r"^\W*(say|ask|why|show|status|plan|list|check|link|more|talk)\b", re.I)
ON_WORDS = ("on", "enable", "enabled")


def is_on(path: Path) -> bool:
    if path == F_STATE:
        try:
            return path.read_text(encoding="utf-8").strip().split()[0].lower() == "on"
        except Exception:
            return False
    return path.exists()


def set_state(on: bool) -> None:
    RT.mkdir(parents=True, exist_ok=True)
    F_STATE.write_text(("on " if on else "off ") + datetime.now(timezone.utc).isoformat() + "\n", encoding="utf-8")


def acceptable(text: str, yesno: bool, emoji: bool, pico: bool) -> bool:
    if pico and len(text) <= 5:
        return True
    if text in BASE | (YESNO if (yesno or emoji) else set()):
        return True
    if not emoji or not text:
        return False
    if any(unicodedata.category(c)[0] in "LN" for c in text):
        return False
    return any(unicodedata.category(c) in ("So", "Sk") for c in text)


def last_reply(transcript_path: str | None) -> str:
    if not transcript_path or not os.path.exists(transcript_path):
        return ""
    last_txt = ""
    for line in Path(transcript_path).read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if obj.get("type") == "PLANNER_RESPONSE" and isinstance(obj.get("content"), str):
            if obj["content"].strip():
                last_txt = obj["content"].strip()
        elif obj.get("type") == "assistant":
            parts = [b.get("text", "") for b in obj.get("message", {}).get("content", []) if isinstance(b, dict) and b.get("type") == "text"]
            if parts:
                last_txt = "".join(parts).strip()
    return last_txt


def main() -> None:
    raw = "" if sys.stdin.isatty() else sys.stdin.read().strip()
    payload = json.loads(raw) if raw else {}
    event = (sys.argv[1] if len(sys.argv) > 1 else "") or payload.get("hookEventName") or payload.get("hook_event_name") or ""

    if event == "SessionStart":
        for f in (F_YESNO, F_EMOJI, F_PICO, F_EXEMPT):
            f.unlink(missing_ok=True)
        sys.stdout.write("{}\n")
        return

    if event in ("PreInvocation", "UserPromptSubmit"):
        if int(payload.get("invocationNum", 0)) != 0:
            sys.stdout.write("{}\n")
            return
        prompt = (payload.get("lastUserInput") or payload.get("prompt") or "").strip()
        RT.mkdir(parents=True, exist_ok=True)
        if m := DOT_CMD.search(prompt):
            set_state(m.group(1).lower() in ON_WORDS)
            F_EXEMPT.unlink(missing_ok=True)
        elif m := YESNO_CMD.search(prompt):
            F_YESNO.write_text("1") if m.group(1).lower() in ON_WORDS else F_YESNO.unlink(missing_ok=True)
        elif m := EMOJI_CMD.search(prompt):
            if m.group(1).lower() in ON_WORDS:
                F_EMOJI.write_text("1"); F_YESNO.write_text("1")
            else:
                F_EMOJI.unlink(missing_ok=True)
        elif m := PICO_CMD.search(prompt):
            F_PICO.write_text("1") if m.group(1).lower() in ON_WORDS else F_PICO.unlink(missing_ok=True)
        elif is_on(F_STATE) and EXEMPT_RE.search(prompt):
            F_EXEMPT.write_text("1")

        if is_on(F_STATE) and not F_EXEMPT.exists():
            msg = "DOTMODE ACTIVE: Final reply must be strictly one symbol from: . ? ! .. ... X X. ~ :"
            sys.stdout.write(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}) + "\n")
            return
        sys.stdout.write("{}\n")
        return

    if event == "Stop":
        if F_EXEMPT.exists():
            F_EXEMPT.unlink(missing_ok=True)
            sys.stdout.write("{}\n")
            return
        if not is_on(F_STATE) or payload.get("continuationActive"):
            sys.stdout.write("{}\n")
            return
        reply = last_reply(payload.get("transcriptPath"))
        if not reply or acceptable(reply, F_YESNO.exists(), F_EMOJI.exists(), F_PICO.exists()):
            sys.stdout.write("{}\n")
            return
        reason = "DOTMode active: reply with strictly one acceptable symbol (. ? ! .. ... X X. ~ :)."
        decision = "block" if ("hook_event_name" in payload and "hookEventName" not in payload) else "continue"
        sys.stdout.write(json.dumps({"decision": decision, "reason": reason}) + "\n")
        return

    sys.stdout.write("{}\n")


if __name__ == "__main__":
    main()
