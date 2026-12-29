**English** | [繁體中文](README.zh-TW.md)

# claude-auto-clear

Claude Code clears its own long chats, then carries on where it was.

![Demo](docs/demo.webp)

*An illustration with made-up data.*

Every message sends the whole chat again, so long chats use up your quota faster. `/clear` fixes that, but you have to notice, write down where you were, and explain it again. This does all three for you.

## Install

You need Claude Code, Python 3 and macOS or Linux (only tried on macOS). Clearing by itself also needs [Herdr](https://herdr.dev), because its `hc` command does the typing. Without Herdr you still get the red reminder and `/c`, and type `/clear` yourself.

```bash
git clone https://github.com/gino2013/claude-auto-clear
python3 claude-auto-clear/auto-clear.py
```

Chats you open from then on use it. The first time, Claude Code may ask whether the `auto` command may run; allow it, or it cannot clear by itself.

To undo it: `python3 claude-auto-clear/auto-clear.py --off` (the savings record in `~/.claude/clear-saved` stays)

## What happens

1. A chat has been compacted twice. The status line turns red and Claude is told to finish the small step it is on.
2. Claude saves the task, what is done and what is next, and ends its turn.
3. `/clear` and then `/c` are typed into that terminal.
4. `/c` reads the saved note, and Claude does the next step.

It does not clear when the work is finished, when Claude is waiting for your answer, when the terminal shows an error or a question, or when the same terminal was cleared in the last 30 minutes. Then you get the reminder instead.

| Command | What it does |
|---|---|
| `/c` | Go on with what this terminal was doing. Also works after you clear by hand. |
| `/night` | You are going to sleep: Claude carries on without you, and leaves deleting, spending and publishing for the morning. Ends after 12 hours or with `/night off`. |

## The broom: how much clearing saved

Every clear is counted. `clear_saved.py` (installed in `~/.claude`) compares the chat that followed with what compacting instead would have carried. It is an **estimate**, not a bill or a quota reading. If you already have a `~/.claude/clear_saved.py`, it is left alone.

For a button on the Herdr bottom bar that shows the numbers, copy the mod:

```sh
cp -R claude-auto-clear/broom ~/.config/herdr-app/mods/
```

Then add it to your layout: put this block in the `bottom-bar` row of your layout file in `~/.config/herdr-app/layouts/`:

```json
{ "id": "broom", "type": "block", "content": { "mod": "broom" }, "size": { "px": 140 } }
```

On Baodr the folder is `~/.config/baodr`, not `~/.config/herdr-app`.

The button appears after the first clear.

## Good to know

- **Do not leave half a message in the input box** when it is about to clear: `/clear` would be typed after it.
- The old chat is not deleted. `claude --resume` still finds it.
- It adds two hooks, a status line and two commands to every `~/.claude*` account folder. Your own status line stays, below the red line. Each `settings.json` is copied to `settings.json.before-auto-clear` first, and commands you already have are left alone.
- Notes stay on your computer, in `~/.claude/auto-clear`, and the savings record in `~/.claude/clear-saved`. Nothing is sent anywhere.
- Already using `clear-reminder` from [herdr-quota-bar](https://github.com/gino2013/herdr-quota-bar)? Turn it off first; this replaces it.
- To clear earlier or later, change `LIMIT` at the top of `auto-clear.py` and run it again.

Test: `python3 test_auto_clear.py` (uses a throwaway home folder, not your settings).

[MIT](LICENSE)
