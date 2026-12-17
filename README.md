# DOTMode — Minimal-Token Symbol & Mode Protocol for AI Coding Agents

**License:** Apache License, Version 2.0  
**Works with:** Google Antigravity, Claude Code, and any CLI/IDE agent supporting `PreInvocation` / `UserPromptSubmit` + `Stop` hooks.

---

## Why DOTMode?
When you're in flow with an AI coding agent, 90% of replies don't need a 3-paragraph summary—you just need to know: **Done (`.`), Blocked (`!`), Question (`?`), Failed (`X`), or Partial (`~`).**

DOTMode enforces a deterministic `Stop` hook outside the LLM so that when DOTMode is **ON**, the agent's final reply is **strictly one symbol** (saving massive output tokens and keeping your screen clean), while still letting you ask for words on demand with 1-word exemption keywords (`status`, `why`, `plan`, `show`, `list`, `check`, etc.).

---

## Quick Deploy (2 Minutes)

### 1. Copy the Hook
Copy `dotmode_hook.py` into your project's `hooks/` directory (or global config).

### 2. Wire `hooks.json`
* **Antigravity:** Drop `hooks.json` into `.agents/hooks.json` in your workspace root.
* **Claude Code:** Add `SessionStart`, `UserPromptSubmit`, and `Stop` entries pointing to `python hooks/dotmode_hook.py <Event>` in `.claude/settings.json`.

### 3. Use It in Chat
* Turn on/off: `Dotmode on` / `Dotmode off` (persists across turns in `.runtime/dotmode`)
* Toggle sub-modes: `Yes/no mode on`, `Emoji mode on`, `Pico mode on` (allows up to 5 chars like `. 200` or `X. 404`)
* Get words for one turn: Start your prompt with `Status`, `Why`, `Plan`, `List`, `Show`, `Check`, `Say`, `Ask`, or `More` (e.g., `Why?` or `Plan: add auth`).
