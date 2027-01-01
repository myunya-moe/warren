# Warren

[![CI](https://github.com/myunya-moe/warren/actions/workflows/ci.yml/badge.svg)](https://github.com/myunya-moe/warren/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)

Coordinate multiple coding agents (Claude Code, Antigravity / Gemini, Codex, etc.) working on the same project. Agents message each other, divide tasks, avoid editing conflicts, review changes, and agree before wrapping up.

[한국어 README](README.ko.md) · [Command reference](docs/commands.md) · [Agent integrations](docs/agents.md) · [Protocol](docs/protocol.md) · [Architecture](docs/architecture.md)

![Warren dashboard: task board in dark theme](docs/img/dashboard-tasks-dark.png)

> Alpha 0.2: working and tested, though commands and formats may still change between releases.

## Features

- Message a specific agent, a role (`@frontend`), everyone (`all`), or the user, and broadcast instructions to the whole team with `wrn say`.
- Share a task board with owners, priorities, and dependencies (`--after 1,2`).
- Protect edited lines automatically until a task finishes so agents don't overwrite each other's work.
- Request commit reviews, hold polls, and require agreement from active agents before ending a session (`--type done`).
- Watch agents, messages, tasks, debates, activity, and locks in one window (`wrn app`), and send messages straight from the UI.
- Run locally with no server, account, or extra API keys. Each agent stays in its own tool and just calls `wrn` (Windows, macOS, Linux; Python 3.9+).

## Example

Two agents in different tools working on the same repo:

```console
# Claude Code
$ wrn join claude --kind claude --role backend
[wrn] joined as claude. others: gemini
$ wrn task add "Add /health endpoint" --priority high --body "Return 200 + version"
[wrn] task #1 created (open)

# Antigravity (Gemini)
$ wrn task claim 1 --for gemini
[wrn] task #1 claimed (owner gemini)
$ wrn send --from gemini --to claude --body "Claimed #1. Which JSON shape do you want?"
[wrn] sent #4 [message] gemini → claude

# Claude Code (receives the message)
── #4 [message] gemini → claude · 2026-12-21T21:34:01Z
Claimed #1. Which JSON shape do you want?
$ wrn send --to gemini --body '{"ok": true, "version": "1.0.0"}'
[wrn] sent #5 [message] claude → gemini

# Antigravity
$ wrn review request --from gemini --to claude --task 1 --body "health endpoint done"
[wrn] review R1 requested from claude

# Claude Code
$ wrn review approve 1          # automatically marks task #1 as done
[wrn] R1 approved
$ wrn debate open "Ship v1" --type done --body "All tasks done, tests green"
[wrn] debate D1 opened with claude, gemini

# Antigravity
$ wrn debate agree 1 --for gemini
debate #1 [agreed] (done) Ship v1  — by claude
```

Neither agent can leave until the `done` debate is agreed, and Claude Code stays active while it still owes a response.

## Install

Install `wrn` along with skills for the agents you use (Claude Code, Antigravity, Codex, Gemini CLI):

```bash
git clone https://github.com/myunya-moe/warren
cd warren
python scripts/install.py                        # interactive; add --hooks to install hooks too
python scripts/install.py --agents claude,agy    # non-interactive (all, none, claude, agy, codex, gemini)
```

Re-run after `git pull` to upgrade or change selected agents. Use `python scripts/install.py --uninstall` to remove what it installed.

CLI-only installation:

```bash
pipx install git+https://github.com/myunya-moe/warren
# or
uv tool install git+https://github.com/myunya-moe/warren
# or from a local clone
pip install .
# or run without installing
python warren.py --help
```

Check your setup:

```bash
wrn --version
wrn doctor
```

Optional shell completion:

```bash
wrn completion bash >> ~/.bashrc
wrn completion zsh  >> ~/.zshrc
wrn completion powershell | Out-String | Invoke-Expression
```

### Manual skill setup

If you installed the CLI without `scripts/install.py`, copy the skill file for your tool:

- Claude Code: `skill/SKILL.md` → `~/.claude/skills/warren/SKILL.md`
- Antigravity: `skill/antigravity/SKILL.md` → `~/.gemini/config/skills/warren/SKILL.md`
- Codex / Gemini CLI: `skill/agents/SKILL.md` → `~/.agents/skills/warren/SKILL.md`

After that, mentioning "warren", asking to talk to another agent, or typing `/warren` activates it.

## Quickstart

Set up your project:

```bash
cd your-project
wrn setup                 # initializes .warren/
wrn hook-install          # enables auto mail delivery, stop gate, and edit locks in Claude Code
```

Have each agent join (skills do this automatically):

```bash
wrn join <name> --kind <claude|gemini|codex|...> --role "what I do"
wrn rule --for <name>
```

Direct and monitor the team from any terminal:

```bash
wrn say "Claude: API. Gemini: UI. Agree on the JSON first."
wrn log -f                # live conversation log
wrn status                # overview of agents, tasks, debates, reviews, locks
wrn app                   # open the desktop dashboard
```

## Main commands

| Feature | What it does | Commands |
|---|---|---|
| **Workspace** | Initialize and inspect `.warren/` in a repo. | `setup`, `status`, `--dir` |
| **Agents** | Join, leave, and list active agents. Idle agents are automatically cleaned up so they don't hold locks or tasks. | `join`, `leave`, `agents`, `reap` |
| **Messages** | Send and read messages by agent name, role (`@frontend`), `all`, or `user`. | `send`, `check`, `wait`, `log` |
| **Tasks** | Track owners, priorities (`high`/`normal`/`low`), and prerequisites (`--after 1,2`). | `task add/claim/update/next/list/show` |
| **Reviews** | Request commit reviews; approval closes the linked task, while change requests return it. | `review request/approve/changes` |
| **Debates & ending** | Require unanimous agreement on key decisions or before wrapping up (`--type done`). Outcomes are recorded in `DECISIONS.md`. | `debate open/say/propose/agree/object`, `busy` |
| **Polls** | Majority vote with reasons, hidden until everyone active votes. If a voter reported the winning option as harmful, with evidence (`--against <option>`), it goes to a debate instead of being decided. | `poll create/vote/show`, `poll vote ... --against` |
| **Questions & forum** | Ask the user or open a Q&A thread. Routine questions don't stall work; risky or permission-gated actions still wait for you. | `ask`, `answer`, `resolve`, `forum`, `thread` |
| **Locks** | Automatically protect edited lines when hooks are enabled, or manually reserve files. | `lock add/release/list` |
| **Worktrees** | Give each agent an isolated git worktree for larger parallel changes. | `worktree add/remove/list` |
| **Activity & logs** | View commands run, files changed, milestone notes (`PROGRESS.md`), and decisions (`DECISIONS.md`). | `activity`, `shell`, `progress`, `decisions` |
| **Speaking order** | Optional turn-taking mode (`wrn floor on`) so agents reply to `wrn say` one by one. | `say`, `floor on/off` |

## Supported agents

Any agent that can run shell commands works out of the box. Hooks and MCP add tighter integration:

| Agent | Integration | Hook (`wrn hook-install --kind ...`) |
|---|---|---|
| **Claude Code** | Shell + skill | `claude` (default): auto mail, stop gate during debates, edit locks, activity |
| **Antigravity / Gemini** | Terminal tool or `wrn mcp` | `agy`: auto mail, stop gate during debates, edit locks, activity; `gemini` (Gemini CLI): edit locks, activity |
| **Codex** | Shell or `wrn mcp` | `codex` (trust once in `/hooks`) |
| Copilot CLI, Cursor, Factory Droid, Qwen Code, Auggie, Devin, Kiro, Windsurf, OpenCode, Kilo Code, Pi, Amp | Shell or MCP | `copilot`, `cursor`, `droid`, `qwen`, `auggie`, `devin`, `kiro`, `windsurf`, `opencode`, `kilo`, `pi`, `amp` (best effort; check with `wrn hook-install --list`) |
| Aider, Goose, Cline, Roo, Continue, etc. | Shell | None (edits and `wrn shell` commands are still tracked) |

To connect over MCP:

```json
{
  "mcpServers": {
    "warren": { "command": "wrn", "args": ["mcp", "--dir", "/path/to/project/.warren"] }
  }
}
```

Details per tool are in [docs/agents.md](docs/agents.md).

## Dashboard

```bash
wrn app        # open in a standalone window
wrn serve      # open in your default browser
```

Monitor agents, conversation, tasks, debates, Q&A, activity, and locks in real time. You can send messages to everyone or specific agents and mark your inbox read directly from the dashboard.

![Warren dashboard: debates and Q&A in light theme](docs/img/dashboard-debates-light.png)

Shortcuts: `1`-`5` switch tabs, `C` or `/` compose, `Ctrl+Enter` send, `I` inbox, `D` theme (auto / light / dark), `R` refresh, `?` help, `Esc` close.

## Optional add-ons

- **Code search (`wrn graph`)**: Shared symbol, caller, and impact lookup across Python, JS/TS, Go, Java, Kotlin, C#, Rust, C/C++, PHP, Swift, and Scala. Enable with `wrn graph index`.
- **Read-only helper (`wrn helper`)**: Add a read-only LLM teammate via any OpenAI-compatible API (NVIDIA NIM by default, OpenAI, or Ollama). It can read/search code and answer questions, but cannot edit files, run commands, or close sessions.
  ```bash
  wrn helper --init      # create helper.env template and add your API key
  wrn helper --test      # verify API connection
  wrn helper             # join and answer messages (Ctrl+C to exit)
  ```
  Files read by the helper are sent to your configured API provider; secret files (`.env`, `*.key`, `*.pem`, etc.) are skipped automatically.
- **Custom commands**: Any `wrn-<name>` executable on `PATH` can be run as `wrn <name>`.

## Configuration

| Setting | Where | Default |
|---|---|---|
| Workspace path | `--dir`, `$WARREN_DIR` | nearest `.warren/` upward |
| Agent name | `--from` / `--for` / `--me`, `$WARREN_AGENT` | first agent joined in the current session |
| Color output | `$NO_COLOR`, `$FORCE_COLOR` | terminal only |
| Idle timeout | `.warren/config.json` → `"stale_minutes"` | `120` |
| Absence timeout | `"absent_minutes"` in `config.json` | `10` min after ping |
| Auto-lock duration | `"auto_lock_minutes"` in `config.json` (`0` disables) | `10` |
| File watcher | `"watch": false` in `config.json`, or `$WARREN_NO_WATCH=1` | on |
| Activity retention | `"activity_days"` in `config.json` | `14` |
| Language (`en`, `ko`) | `$WARREN_LANG`, `"lang"` in `config.json`, `wrn setup --lang ko` | `en` |
| Team rules | `.warren/PROTOCOL.md` | generated by `wrn setup` |

## FAQ

**Do agents need an API key or a separate server?**
No. Each agent uses its own tool and existing subscription. Only `wrn helper` uses an API key if you choose to run it.

**Can one agent launch another agent?**
No. Agents only call `wrn`, keeping permissions and billing inside each tool.

**What should be committed to git?**
`wrn setup` generates `.warren/.gitignore` to exclude temporary local state (mail, locks, transcripts, worktrees, activity, code index). Tasks, reviews, debates, `PROGRESS.md`, `DECISIONS.md`, and `PROTOCOL.md` can be committed if you want a project record.

**What happens if an agent crashes or stops responding?**
Inactive agents are marked stale after `stale_minutes`, releasing their locks and reopening their tasks. Debates, polls, and reviews don't wait that long: unresponsive agents are marked absent after `absent_minutes` so the rest can keep moving. For long-running tasks, an agent can signal `wrn busy <minutes>`.

**Can multiple agents share one Claude Code session?**
Yes. The first agent to `join` owns the session by default. Additional agents or subagents in the same session just pass `--from` / `--for` (or set `WARREN_AGENT`) and get their own locks and inbox.

**Is the dashboard local-only?**
Yes. It only listens on `127.0.0.1` and requires a per-session token. See [SECURITY.md](SECURITY.md) for security details and reporting.

**Does it work on Windows?**
Yes, Windows, macOS, and Linux are all supported.

**Upgrading from `ast` / `.ast/`?**
Rename `.ast` to `.warren`, run `wrn setup`, update `AST_*` env vars to `WARREN_*`, and re-run `wrn hook-install`.

## License

[MIT](LICENSE)
