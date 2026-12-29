"""Runs everything in a throwaway home folder with a stand-in for hc: python3 test_auto_clear.py"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).parent
with tempfile.TemporaryDirectory() as d:
    home = Path(d).resolve(); claude = home / ".claude"; data = claude / "auto-clear"; bin = home / "bin"
    claude.mkdir(); bin.mkdir()
    mine = {"statusLine": {"type": "command", "command": "echo MINE"}, "theme": "dark"}
    (claude / "settings.json").write_text(json.dumps(mine))
    (bin / "hc").write_text('''#!/bin/sh
echo "$* ${HC_TERMINAL_ID:-none}" >> "$HOME/calls"
[ "$1" = wait ] && cat "$HOME/state"
exit 0
''')
    (bin / "hc").chmod(0o755)
    env = {**os.environ, "HOME": str(home), "PATH": f"{bin}:{os.environ['PATH']}", "HC_TERMINAL_ID": "t9"}

    def run(*args, script=data / "auto-clear.py", feed="", **more):
        return subprocess.run([sys.executable, str(script), *args], input=feed, capture_output=True, text=True, env={**env, **more})

    def finished():
        log = next(data.glob("auto-*.log"))
        for _ in range(150):
            if log.read_text():
                return log.read_text()
            time.sleep(.1)
        raise AssertionError("never finished")

    r = run(script=HERE / "auto-clear.py"); assert r.returncode == 0, r.stderr
    chat = home / "chat.jsonl"; info = json.dumps({"transcript_path": str(chat)})
    line = json.dumps({"type": "system", "subtype": "compact_boundary"}, separators=(",", ":")) + "\n"
    chat.write_text(line); assert run("compacted", feed=info).stdout == ""
    chat.write_text(line * 2); out = json.loads(run("compacted", feed=info).stdout)
    assert " auto " in out["hookSpecificOutput"]["additionalContext"] and "/clear" in out["systemMessage"]
    shown = run("status", str(claude / "settings.json"), feed=info).stdout; assert "Compacted 2" in shown and "MINE" in shown

    # refuses: nothing to go on with, or not in Herdr
    assert run("auto", "").returncode and run("auto", "task A", HC_TERMINAL_ID="").returncode and not (home / "calls").exists()
    # an error or a question on screen: nothing is typed
    (home / "state").write_text('{"ended": true, "status": "blocked"}')
    assert run("auto", "task A").returncode == 0 and "not typed" in finished() and "send" not in (home / "calls").read_text()
    # not twice in a row
    assert run("auto", "task A").returncode
    next(data.glob("auto-*.log")).unlink(); (home / "calls").unlink()
    # the real thing: /clear, then /c, and not marked as coming from an agent
    (home / "state").write_text('{"ended": true, "status": "idle"}')
    assert run("auto", "task A, next: test").returncode == 0 and "Cleared and resumed" in finished()
    assert [c for c in (home / "calls").read_text().splitlines() if c.startswith("send")] == ["send t9 /clear none", "send t9 /c none"]
    assert "task A, next: test" in run("load").stdout

    assert run("night", "on").returncode == 0 and "systemMessage" not in json.loads(run("compacted", feed=info).stdout)
    r = run("--off", script=HERE / "auto-clear.py"); assert r.returncode == 0, r.stderr
    assert json.loads((claude / "settings.json").read_text()) == mine and not data.exists() and not list((claude / "commands").glob("*"))
print("OK")
