"""Antigravity: mail arrives before the next call of the model, and a turn does not end while somebody waits for an answer.

The payloads follow Antigravity's own documentation of hooks.json (events PreInvocation and Stop).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from wrnlib import read_json, sibling, warren_module, wrn

W = warren_module()


@pytest.fixture()
def pair(tmp_path: Path) -> Path:
    wrn(tmp_path, "setup")
    wrn(tmp_path, "join", "ann")
    wrn(tmp_path, "join", "gem", "--kind", "gemini", env={"ANTIGRAVITY_CONVERSATION_ID": "c-1"})
    for n in ("ann", "gem"):
        wrn(tmp_path, "check", "--for", n)
    return tmp_path


def fire(proj: Path, event: str, conversation: str = "c-1", **more) -> dict:
    ev = {"conversationId": conversation, "workspacePaths": [str(proj)], "cwd": str(proj), "modelName": "auto", "hookEventName": event, **more}
    out = wrn(proj, "hook", "--kind", "agy", input_text=json.dumps(ev)).stdout
    assert out.isascii()  # whatever code page the console has
    return json.loads(out)


def text(reply: dict) -> str:
    assert set(reply) == {"injectSteps"} and len(reply["injectSteps"]) == 1  # one unknown key, and Antigravity drops all of it
    step = reply["injectSteps"][0]
    assert set(step) == {"systemMessage"} and set(step["systemMessage"]) == {"systemMessage"}
    return step["systemMessage"]["systemMessage"]


def test_mail_arrives_once_before_the_next_model_call(pair: Path) -> None:
    assert fire(pair, "PreInvocation", invocationNum=0, initialNumSteps=1) == {}
    wrn(pair, "send", "--from", "ann", "--to", "gem", "--body", "\uc548\ub155 \u2192 parser is done")
    assert "\uc548\ub155 \u2192 parser is done" in text(fire(pair, "PreInvocation", invocationNum=3, initialNumSteps=9))
    assert fire(pair, "PreInvocation", invocationNum=4, initialNumSteps=12) == {}
    assert "no unread" in wrn(pair, "check", "--for", "gem").stdout


def test_another_conversation_or_folder_gets_nothing_and_takes_nothing(pair: Path, tmp_path_factory) -> None:
    wrn(pair, "send", "--from", "ann", "--to", "gem", "--body", "for gem only")
    assert fire(pair, "PreInvocation", conversation="c-2") == {} == fire(pair, "Stop", conversation="c-2", terminationReason="NO_TOOL_CALL")
    other = tmp_path_factory.mktemp("no_tunnel")
    assert fire(other, "PreInvocation") == {}
    assert "for gem only" in text(fire(pair, "PreInvocation"))


def test_a_turn_goes_on_while_somebody_waits_for_an_answer(pair: Path) -> None:
    stop = {"terminationReason": "NO_TOOL_CALL", "fullyIdle": True}
    assert fire(pair, "Stop", **stop) == {}
    wrn(pair, "debate", "open", "Use sqlite", "--body", "one table", "--from", "ann")
    r = fire(pair, "Stop", **stop)
    assert set(r) == {"decision", "reason"} and r["decision"] == "continue" and "Use sqlite" in r["reason"]
    wrn(pair, "check", "--for", "gem")
    assert fire(pair, "Stop", continuationActive=True, **stop) == {}  # said once in this turn: no endless loop
    wrn(pair, "send", "--from", "ann", "--to", "gem", "--body", "news")
    assert "news" in fire(pair, "Stop", continuationActive=True, **stop)["reason"]
    assert fire(pair, "Stop", continuationActive=True, **stop) == {}


@pytest.mark.parametrize("why", ["USER_CANCELED", "ERROR", "MAX_INVOCATIONS", "MAX_FORCED_INVOCATIONS"])
def test_what_the_user_or_an_error_ended_stays_ended_and_keeps_its_mail(pair: Path, why: str) -> None:
    wrn(pair, "send", "--from", "ann", "--to", "gem", "--body", "later")
    assert fire(pair, "Stop", terminationReason=why) == {}
    assert read_json(pair / ".warren" / "agents" / "gem.json")["turn_over"]
    assert "later" in text(fire(pair, "PreInvocation", invocationNum=0))


def test_no_extra_notice_for_who_gets_mail_from_the_hook(pair: Path, capsys) -> None:
    wrn(pair, "send", "--from", "ann", "--to", "gem", "--body", "x")
    W._tell_mail(pair / ".warren", "gem")
    assert "wrn check" in capsys.readouterr().err
    fire(pair, "PreInvocation")
    wrn(pair, "send", "--from", "ann", "--to", "gem", "--body", "y")
    W._tell_mail(pair / ".warren", "gem")
    assert capsys.readouterr().err == ""
    wrn(pair, "join", "gem", "--kind", "gemini", env={"ANTIGRAVITY_CONVERSATION_ID": "c-1"})  # maybe the hook is gone by now
    W._tell_mail(pair / ".warren", "gem")
    assert "wrn check" in capsys.readouterr().err


def test_install_adds_what_an_older_install_lacks(tmp_path: Path, monkeypatch) -> None:
    act, path = sibling("warren_activity"), tmp_path / "hooks.json"
    monkeypatch.setitem(act.SPEC["agy"], "path", str(path))
    old = {"enabled": False, "PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": "wrn hook --kind agy --event pre"}]}], "PostToolUse": []}
    path.write_text(json.dumps({"lint": {"Stop": []}, "warren": old}), encoding="utf-8")
    assert act.outdated("agy")
    assert act.install("agy")[1] == ["PreInvocation", "Stop"]
    s = read_json(path)
    assert s["lint"] == {"Stop": []} and {k: s["warren"][k] for k in old} == old  # the rest stays as it was
    for ev in ("PreInvocation", "Stop"):  # a flat list, unlike the tool events
        assert s["warren"][ev][0]["command"].endswith("hook --kind agy") and "hooks" not in s["warren"][ev][0]
    assert not act.outdated("agy") and act.install("agy")[1] == []
    path.unlink()
    assert act.install("agy")[1] == ["PreToolUse", "PostToolUse", "PreInvocation", "Stop"] and not act.outdated("agy")
