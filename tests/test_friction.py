"""What costs agents turns, tokens or time without helping them, and reminders that cost little and help."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from test_consensus import later
from wrnlib import ROOT, box, clean_env, read_json, sibling, until, warren_module, wrn, wrn_popen

W = warren_module()


def hook(proj: Path, who: str, event: str, kind: str = "claude", **ev) -> str:
    args = ("hook",) if kind == "claude" else ("hook", "--kind", kind)
    return wrn(proj, *args, input_text=json.dumps({"hook_event_name": event, "session_id": who, "cwd": str(proj), **ev})).stdout


@pytest.fixture()
def duo(tmp_path: Path) -> Path:
    wrn(tmp_path, "setup")
    for n in ("ann", "bob"):
        wrn(tmp_path, "join", n, "--kind", "claude", env={"CLAUDE_CODE_SESSION_ID": n})
        wrn(tmp_path, "check", "--for", n)
    wrn(tmp_path, "check", "--for", "ann")
    return tmp_path


# ── a long command is work ──

def _pre(proj: Path, who: str, command: str, minutes_ago: float) -> None:
    hook(proj, who, "PreToolUse", tool_name="Bash", tool_input={"command": command}, tool_use_id="t1")
    f = proj / ".warren" / "activity" / f"{who}.jsonl"
    rec = json.loads(f.read_text(encoding="utf-8").splitlines()[-1])
    began = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    f.write_text(json.dumps({**rec, "ts": began.isoformat()}) + "\n", encoding="utf-8")
    a = proj / ".warren" / "agents" / f"{who}.json"
    a.write_text(json.dumps({**read_json(a), "last_active": began.strftime("%Y-%m-%dT%H:%M:%SZ"), "last_seen": began.strftime("%Y-%m-%dT%H:%M:%SZ")}), encoding="utf-8")


@pytest.mark.parametrize("command, minutes, working", [("pytest -q", 25, True), ("pytest -q", 40, False), ("wrn wait", 25, False)])
def test_a_running_command_counts_as_work_for_a_while(duo: Path, command: str, minutes: int, working: bool) -> None:
    _pre(duo, "ann", command, minutes)
    quiet = datetime.now(timezone.utc) - W._last_active(duo / ".warren", "ann", read_json(duo / ".warren" / "agents" / "ann.json"))
    assert (quiet < timedelta(minutes=1)) is working


def test_what_ends_a_running_command_and_what_does_not() -> None:
    now = datetime.now(timezone.utc)

    def rec(minute: float, phase: str = "pre", tool: str = "shell", id: str = "c1", source: str = "hook", **more) -> dict:
        return {"source": source, "phase": phase, "tool": tool, "raw_tool": tool, "id": id, "ts": (now - timedelta(minutes=minute)).isoformat(), "summary": "make", **more}
    start, at = rec(15), now - timedelta(minutes=15)
    assert W._still_running({}, [start], at)
    assert W._still_running({}, [start, rec(14, source="watch", phase="post", tool="edit", id="w")], at)  # a file that the command wrote
    assert W._still_running({}, [start, rec(15, id="c2"), rec(13, "post", id="c2")], now - timedelta(minutes=13))  # one that started with it has ended
    assert not W._still_running({}, [start, rec(14, "post")], at)
    assert not W._still_running({}, [start, rec(14, "post", "read", "r1")], at)  # it failed, and the agent did something else
    assert not W._still_running({}, [start], now - timedelta(minutes=14))  # or answered
    early = [rec(15.2, id="c0"), start, rec(14.9, "post", id="c0")]  # one that was running already ended after this one began
    assert W._still_running({}, early, now - timedelta(minutes=14.9))
    assert not W._still_running({"turn_over": at.timestamp() + 0.8}, [start], at)  # cancelled, and the turn ended within the same second
    assert W._still_running({"turn_over": at.timestamp() - 1}, [start], at)
    assert not W._still_running({}, [rec(15, tool="edit")], at) and not W._still_running({}, [rec(15, blocked=True)], at)
    assert not W._still_running({}, [], at)
    import os
    import platform
    on = f"{os.name}:{platform.node()}"
    gone = subprocess.Popen([sys.executable, "-c", ""])
    gone.wait()
    assert W._still_running({"host": {"pid": os.getpid(), "on": on}}, [start], at)
    assert W._still_running({"host": {"pid": gone.pid, "on": "elsewhere"}}, [start], at)
    if W._pid_alive(gone.pid) is False:
        assert not W._still_running({"host": {"pid": gone.pid, "on": on}}, [start], at)  # Claude itself was closed


def test_the_end_of_a_turn_is_written_down_at_once(duo: Path) -> None:
    """A command that fails reports no end, so without this its agent would seem to work on for half an hour."""
    f = duo / ".warren" / "agents" / "ann.json"
    for event in ("Stop", "UserPromptSubmit"):
        just = (datetime.now(timezone.utc) - timedelta(seconds=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
        f.write_text(json.dumps({**read_json(f), "last_active": just}), encoding="utf-8")
        hook(duo, "ann", event)
        assert read_json(f)["last_active"] > just and time.time() - read_json(f)["turn_over"] < 30


# ── notices do not wake anybody ──

def test_wait_sleeps_through_joins_and_claims_but_not_through_mail(duo: Path) -> None:
    wrn(duo, "task", "add", "T", "--body", "b", "--from", "ann")
    wrn(duo, "check", "--for", "bob")
    wrn(duo, "task", "claim", "1", "--for", "bob")
    wrn(duo, "join", "eve")
    assert wrn(duo, "wait", "--for", "ann", "--timeout", "0.2", "--poll", "0.02").returncode == 124
    assert hook(duo, "ann", "Stop") == ""  # nor do they keep a turn from ending
    wrn(duo, "send", "--from", "bob", "--to", "ann", "--body", "hello")
    r = wrn(duo, "wait", "--for", "ann", "--timeout", "0.2", "--poll", "0.02")
    assert r.returncode == 0 and "hello" in r.stdout and "eve" in r.stdout and "#1" in r.stdout  # nothing is lost


def test_wait_wakes_at_once_when_it_looks_while_the_mail_is_being_written(duo: Path, monkeypatch) -> None:
    root, real = duo / ".warren", W._write_json

    def slow(path, *a, **k):
        if "mail" in Path(path).parts:
            time.sleep(1)  # the counter has moved, the mail is not there yet
        return real(path, *a, **k)
    p = wrn_popen(duo, "wait", "--for", "ann", "--timeout", "30", "--poll", "0.02", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert until(lambda: W._is_waiting(root, "ann"))
        time.sleep(0.5)
        monkeypatch.setattr(W, "_write_json", slow)
        W.deliver(root, "bob", ["ann"], "hello")
        sent = time.monotonic()
        out = p.communicate(timeout=40)[0]
        assert p.returncode == 0 and "hello" in str(out)
        assert time.monotonic() - sent < 6  # the safety scan would find it after 10
    finally:
        p.kill()


def test_threads_never_see_a_half_loaded_module(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "slow_to_load.py").write_text("import time\ntime.sleep(0.5)\nvalue = 1\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    lazy = W._Lazy("slow_to_load")
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(lambda _: lazy.value, range(4))) == [1] * 4


def test_who_waits_alone_is_woken_by_company(tmp_path: Path) -> None:
    wrn(tmp_path, "setup")
    wrn(tmp_path, "join", "ann")
    wrn(tmp_path, "join", "bob")
    assert "bob" in wrn(tmp_path, "wait", "--for", "ann", "--timeout", "0.2", "--poll", "0.02").stdout


def test_company_means_somebody_to_work_with(duo: Path) -> None:
    f = duo / ".warren" / "agents" / "bob.json"
    f.write_text(json.dumps({**read_json(f), "kind": "helper"}), encoding="utf-8")
    wrn(duo, "join", "eve")
    assert "eve" in wrn(duo, "wait", "--for", "ann", "--timeout", "0.2", "--poll", "0.02").stdout


# ── no lesson about something that is over ──

def test_topic_comes_with_what_is_open_and_not_with_its_end(duo: Path) -> None:
    wrn(duo, "review", "request", "--to", "bob", "--body", "x", "--from", "ann")
    assert W.TOPICS["review"] in wrn(duo, "check", "--for", "bob").stdout
    wrn(duo, "review", "approve", "1", "--for", "bob")
    told = wrn(duo, "check", "--for", "ann").stdout
    assert "R1" in told and "[wrn help" not in told
    wrn(duo, "review", "request", "--to", "ann", "--body", "y", "--from", "bob")
    assert W.TOPICS["review"] in wrn(duo, "check", "--for", "ann").stdout  # she still gets it when she needs it


def test_a_question_that_was_settled_meanwhile_is_not_explained(duo: Path) -> None:
    wrn(duo, "ask", "Dark mode?", "--to", "user", "--body", "yes or no; my pick: no", "--from", "ann")
    wrn(duo, "answer", "1", "--body", "no", "--from", "bob")  # seen in the app, say; the message is still unread
    assert wrn(duo, "resolve", "1", "--body", "no", "--from", "ann").returncode == 0
    told = wrn(duo, "check", "--for", "bob").stdout
    assert "Dark mode?" in told and "[wrn help" not in told
    wrn(duo, "ask", "Light mode?", "--to", "user", "--body", "yes or no; my pick: yes", "--from", "ann")
    assert W.TOPICS["ask"] in wrn(duo, "check", "--for", "bob").stdout


# ── after a compaction ──

def test_rules_and_open_work_come_back_after_a_compaction(duo: Path) -> None:
    wrn(duo, "task", "add", "Parser", "--body", "b", "--from", "ann", "--assign", "ann")
    wrn(duo, "debate", "open", "Use sqlite", "--body", "p", "--from", "bob")
    wrn(duo, "check", "--for", "ann")
    assert hook(duo, "ann", "SessionStart", source="startup") == "" == hook(duo, "nobody", "SessionStart", source="compact")
    out = json.loads(hook(duo, "ann", "SessionStart", source="compact"))["hookSpecificOutput"]
    text = out["additionalContext"]
    assert out["hookEventName"] == "SessionStart" and W.RULES_MD.splitlines()[5] in text and "Parser" in text and "D1" in text and "bob" in text
    assert len(text) < 3200, len(text)
    wrn(duo, "debate", "open", "Two", "--body", "p", "--from", "bob")
    assert W.TOPICS["debate"] in wrn(duo, "check", "--for", "ann").stdout  # it forgot that too


# ── the hook ──

def test_hook_install_asks_only_where_it_can_matter_and_updates_old_ones(tmp_path: Path, monkeypatch) -> None:
    act, path = sibling("warren_activity"), tmp_path / "settings.json"
    other = {"matcher": "*", "hooks": [{"type": "command", "command": "mine.sh"}]}
    path.write_text(json.dumps({"hooks": {"PreToolUse": [other, {"matcher": "*", "hooks": [{"type": "command", "command": "wrn hook"}]}],
                                          "PostToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": "wrn hook"}]}]}}), encoding="utf-8")
    monkeypatch.setitem(act.SPEC["claude"], "path", str(path))
    assert act.outdated("claude")
    act.install("claude")
    hooks = read_json(path)["hooks"]
    pre = hooks["PreToolUse"][1]["matcher"]
    assert hooks["PreToolUse"][0] == other and len(hooks["PreToolUse"]) == 2 and not re.fullmatch(pre, "Read") and not re.fullmatch(pre, "Grep")
    assert all(re.fullmatch(pre, x) for x in ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash", "PowerShell", "AskUserQuestion"))
    assert hooks["PostToolUse"][0]["matcher"] == "*" and hooks["SessionStart"][0]["matcher"] == "compact"
    assert not act.outdated("claude") and act.install("claude")[1] == []
    act.install("claude", remove=True)
    assert read_json(path)["hooks"] == {"PreToolUse": [other]}


def test_hook_update_leaves_hooks_of_others_in_the_same_group(tmp_path: Path, monkeypatch) -> None:
    act, path = sibling("warren_activity"), tmp_path / "settings.json"
    ours, other = {"type": "command", "command": "wrn hook", "timeout": 10}, {"type": "command", "command": "mine.sh"}
    path.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [other, ours]}, {"matcher": "*", "hooks": [ours]}]}}), encoding="utf-8")
    monkeypatch.setitem(act.SPEC["claude"], "path", str(path))
    act.install("claude")
    pre = read_json(path)["hooks"]["PreToolUse"]
    assert pre[0] == {"matcher": "*", "hooks": [other]} and len(pre) == 2 and pre[1]["hooks"] == [ours] and pre[1]["matcher"] != "*"
    assert not act.outdated("claude") and act.install("claude")[1] == []


def test_antigravity_calls_are_paired_by_their_id() -> None:
    ev = {"conversationId": "g1", "toolCall": {"id": "t7", "name": "run_command", "args": {"CommandLine": "make"}}}
    assert sibling("warren_activity").parse_event(ev, "agy", "pre")["id"] == "t7"


def test_hook_loads_only_what_it_needs(duo: Path) -> None:
    """It starts for every tool call: a heavy import here is paid hundreds of times a session."""
    code = ("import sys, io, json; sys.path.insert(0, sys.argv[1]); import warren\n"
            "sys.stdin = io.StringIO(json.dumps({'session_id': 'ann', 'cwd': sys.argv[2], 'hook_event_name': 'PostToolUse', 'tool_name': 'Read', 'tool_input': {'file_path': 'a'}}))\n"
            "assert warren.main(['hook']) == 0\n"
            "print([m for m in ('argparse', 'subprocess', 'difflib', 'hashlib', 'secrets', 'shutil', 'tempfile') if m in sys.modules])")
    r = subprocess.run([sys.executable, "-c", code, str(ROOT), str(duo)], capture_output=True, text=True, encoding="utf-8")
    assert r.stdout.strip() == "[]", (r.stdout, r.stderr)
    assert (duo / ".warren" / "activity" / "ann.jsonl").exists()


@pytest.mark.parametrize("argv, asked", [(["hook"], (None, None)), (["hook", "--kind", "agy", "--event", "pre"], ("agy", "pre")), (["hook", "--help"], None),
                                         (["hook", "--event", "x"], None), (["hook-install"], None), (["hook", "--dir", "x"], None)])
def test_plain_hook_calls_skip_the_command_line_parser(argv: list[str], asked) -> None:
    assert W._hook_args(argv) == asked


def test_hooks_do_not_write_the_agent_record_every_time(duo: Path) -> None:
    f = duo / ".warren" / "agents" / "ann.json"
    hook(duo, "ann", "PostToolUse", tool_name="Read", tool_input={})
    before = f.stat().st_mtime_ns
    time.sleep(0.02)
    hook(duo, "ann", "PostToolUse", tool_name="Read", tool_input={})
    assert f.stat().st_mtime_ns == before
    f.write_text(json.dumps({**read_json(f), "absent": True}), encoding="utf-8")
    hook(duo, "ann", "PostToolUse", tool_name="Read", tool_input={})
    assert "absent" not in read_json(f)  # it is back: that is written at once


# ── agents whose hook brings no mail ──

def test_other_agents_hear_about_mail_when_they_use_wrn_and_stay_registered_by_working(duo: Path) -> None:
    wrn(duo, "join", "gem", "--kind", "gemini", env={"ANTIGRAVITY_CONVERSATION_ID": "g1"})
    wrn(duo, "check", "--for", "gem")
    wrn(duo, "send", "--from", "ann", "--to", "gem,bob", "--body", "hi")
    def typed(who: str):  # not through the MCP server, which would take it for the answer
        return subprocess.run([sys.executable, str(ROOT / "warren.py"), "task", "list", "--from", who], cwd=duo, env=clean_env({"PYTHONUTF8": "1"}),
                              capture_output=True, text=True, encoding="utf-8", timeout=30)
    r = typed("gem")
    assert "`wrn check`" in r.stderr and "wrn check" not in r.stdout
    assert "wrn check" not in typed("bob").stderr  # Claude Code gets it from the hook
    wrn(duo, "check", "--for", "gem")
    assert "wrn check" not in typed("gem").stderr
    later(duo, 100)
    wrn(duo, "hook", "--kind", "agy", "--event", "post", input_text=json.dumps({"conversationId": "g1", "workspacePaths": [str(duo)], "toolCall": {"name": "read_file", "args": {}}}))
    seen = datetime.fromisoformat(read_json(duo / ".warren" / "agents" / "gem.json")["last_seen"].replace("Z", "+00:00"))
    assert datetime.now(timezone.utc) - seen < timedelta(minutes=1)


def test_antigravity_is_told_about_its_own_hook(monkeypatch) -> None:
    act = sibling("warren_activity")
    monkeypatch.setattr(act, "installed", lambda k, o=None: k == "agy")
    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    assert act.hook_kind("gemini") == "agy" and act.join_hint("gemini") is None


# ── reminders ──

def test_claim_shows_what_to_do_and_an_empty_task_is_noticed(duo: Path) -> None:
    assert "--note" in wrn(duo, "task", "add", "Bare", "--from", "ann").stdout
    assert "--note" not in wrn(duo, "task", "add", "Full", "--body", "the goal", "--from", "ann").stdout
    wrn(duo, "task", "update", "1", "--note", "goal: parse csv", "--from", "ann")
    assert "goal: parse csv" in wrn(duo, "task", "claim", "1", "--for", "bob").stdout
    assert "the goal" in wrn(duo, "task", "claim", "2", "--for", "bob").stdout
    wrn(duo, "task", "add", "Own", "--body", "known", "--from", "bob")
    assert "known" not in wrn(duo, "task", "claim", "3", "--for", "bob").stdout


def test_changed_files_without_a_review_are_mentioned_once_done(duo: Path) -> None:
    def finish(tid: str) -> str:
        return wrn(duo, "task", "update", tid, "--status", "done", "--note", "ran it", "--for", "ann").stdout
    for t in ("code", "talk", "reviewed"):
        wrn(duo, "task", "add", t, "--body", "b", "--from", "ann")
    wrn(duo, "task", "claim", "2", "--for", "ann")
    assert "review request" not in finish("2")  # nothing changed
    wrn(duo, "task", "claim", "1", "--for", "ann")
    (duo / "a.py").write_text("one = 1\n", encoding="utf-8")
    hook(duo, "ann", "PreToolUse", tool_name="Edit", tool_input={"file_path": "a.py", "old_string": "one = 1", "new_string": "one = 2"})
    out = finish("1")
    assert "wrn review request --to bob" in out and "--task 1" not in out  # a finished task cannot go to review again
    wrn(duo, "task", "claim", "3", "--for", "ann")
    wrn(duo, "review", "request", "--to", "bob", "--task", "3", "--from", "ann")
    wrn(duo, "review", "changes", "1", "--body", "fix", "--for", "bob")
    assert "review request" not in finish("3")


def test_what_nobody_verified_reaches_the_user_and_the_record(duo: Path) -> None:
    wrn(duo, "debate", "open", "Done", "--type", "done", "--body", "all done", "--unverified", "the login on iOS", "--from", "ann")
    assert "the login on iOS" in box(duo, "bob")[-1]["body"]
    wrn(duo, "debate", "agree", "1", "--for", "bob")
    assert "the login on iOS" in box(duo, "user")[-1]["body"] and "the login on iOS" in wrn(duo, "decisions").stdout
    wrn(duo, "debate", "open", "Done 2", "--type", "done", "--body", "x", "--from", "ann")
    wrn(duo, "debate", "propose", "2", "--body", "y", "--unverified", "printing", "--from", "bob")
    assert "printing" in box(duo, "ann")[-1]["body"]
