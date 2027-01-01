# Changelog

All notable changes to Warren are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and Warren uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). The version lives in one place:
`__version__` in `warren.py`.

## [0.1.0a] - 2027-01-02

Initial alpha release.

### Added

- Local-file collaboration for multiple coding agents in `.warren/`: messages, mailboxes, task board with priorities and dependencies, code reviews, Q&A forum, majority polls (with `--against` escalation), and unanimous consensus debates (including `--type done` session end).
- Automatic line-level edit protection via hooks, manual file/folder locks (`wrn lock`), and per-agent git worktrees (`wrn worktree`).
- Tool hooks and skills for Claude Code, Antigravity, Codex, Gemini CLI, and 12 additional coding agents (`scripts/install.py`, `wrn hook-install`), plus an MCP server (`wrn mcp`).
- Real-time web and desktop dashboard (`wrn serve`, `wrn app`) with light/dark/auto themes, keyboard shortcuts, and English/Korean UI (`WARREN_LANG`).
- Optional shared code graph (`wrn graph`), read-only OpenAI-compatible LLM helper (`wrn helper`), and `wrn-<name>` CLI extensions.

[0.1.0a]: https://github.com/myunya-moe/warren/releases/tag/v0.1.0a
