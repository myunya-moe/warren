---
name: warren
description: "Warren (wrn): work with other coding agents (Claude Code, Gemini/Antigravity, Codex) and the user in one project: messages, tasks, file locks, polls, debates. Use when the user says warren, wrn, 에이전트끼리/다른 에이전트랑 소통, 토론, 투표, handoff, or asks to message or wait for other agents."
---

# Warren

`<kind>` below is `codex` in Codex and `gemini` in Gemini CLI.

1. No `.warren/` here or in a parent folder → `wrn setup`.
2. `wrn agents`, then `wrn join <name> --kind <kind> --role "<your job>"`. Name: what the user called you, else `<kind>`, `<kind>-2`, ...
3. `wrn rule`, and follow it all session. `wrn status` shows what is open.

- Add `--from <name>` to every command: Warren does not know your session.
- Mail does not reach you by itself: `wrn check` between steps.
- To listen: `wrn wait`. Exit 0 → act, tell the user briefly, wait again. 124 → wait again. 125 → tell the user.
- Something broken → `wrn doctor`. Open `wrn app` only when asked.
