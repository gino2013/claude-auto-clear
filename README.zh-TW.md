[English](README.md) | **繁體中文**

# claude-auto-clear

Claude Code 對話太長時，會自己清理，再接著做原本的事。

![示範](docs/demo.zh-TW.webp)

*示範動畫，內容是假的資料；實際的紅字是英文。*

每傳一句話，整段對話都會重送一次，所以對話越長，額度用得越快。`/clear` 可以解決，但你得自己注意到、記下做到哪、清完再解釋一次。這個工具把三件事都做完。

## 安裝

需要 Claude Code、Python 3，以及 macOS 或 Linux（只在 macOS 試過）。自動清理還需要 [Herdr](https://herdr.dev)，因為是用它的 `hc` 指令幫你打字。沒有 Herdr 也能用紅字提醒和 `/c`，只是 `/clear` 要自己打。

```bash
git clone https://github.com/gino2013/claude-auto-clear
python3 claude-auto-clear/auto-clear.py
```

之後新開的對話就會生效。第一次使用時，Claude Code 可能會問能不能執行 `auto` 指令，要允許才能自動清理。

還原：`python3 claude-auto-clear/auto-clear.py --off`（`~/.claude/clear-saved` 的節省紀錄會留著）

## 運作方式

1. 對話壓縮滿兩次，狀態列出現紅字，Claude 會收到通知，先做完手上這一小步。
2. Claude 存下任務、做完什麼、下一步是什麼，然後結束這一輪。
3. 那個終端機會自動打入 `/clear`，再打入 `/c`。
4. `/c` 讀回剛才存的內容，Claude 接著做下一步。

以下情況不會自動清理，只會提醒你：事情已經做完、Claude 在等你回答、畫面上有錯誤或問題，或同一個終端機 30 分鐘內清過。

| 指令 | 用途 |
|---|---|
| `/c` | 接著做這個終端機原本的事。自己手動清理後也能用。 |
| `/night` | 你要去睡了：Claude 自己做下去，刪除、花錢、公開這類事留到早上。12 小時後或打 `/night off` 結束。 |

## 掃把：清理總共省了多少

每次清理都會記一筆。`clear_saved.py`（裝在 `~/.claude`）拿清完後的對話，和「改用壓縮會多帶多少」相比。這是**估計值**，不是帳單，也不是額度讀數。你本來就有 `~/.claude/clear_saved.py` 的話，不會動它。

想在 Herdr 底部列放一顆看數字的按鈕，先複製 mod：

```sh
cp -R claude-auto-clear/broom ~/.config/herdr-app/mods/
```

再加進版面：把下面這段放進 `~/.config/herdr-app/layouts/` 裡你的版面檔的 `bottom-bar` 那一列：

```json
{ "id": "broom", "type": "block", "content": { "mod": "broom" }, "size": { "px": 140 } }
```

用 Baodr 的話，資料夾是 `~/.config/baodr`，不是 `~/.config/herdr-app`。

第一次清理之後按鈕才會出現。

## 使用前先知道

- **快要清理時，輸入框不要留著打到一半的字**，否則 `/clear` 會接在後面。
- 舊對話不會被刪除，用 `claude --resume` 還找得到。
- 會在每個 `~/.claude*` 帳號資料夾加上兩個掛鉤、一個狀態列和兩個指令。你原本的狀態列會保留在紅字下面；改之前會先把 `settings.json` 備份成 `settings.json.before-auto-clear`，你已經有的同名指令不會被動到。
- 存下的內容只在你的電腦裡（`~/.claude/auto-clear`，節省紀錄在 `~/.claude/clear-saved`），不會傳到任何地方。
- 已經在用 [herdr-quota-bar](https://github.com/gino2013/herdr-quota-bar) 的 `clear-reminder`？請先關掉它，這個可以取代它。
- 想早一點或晚一點清理，改 `auto-clear.py` 開頭的 `LIMIT`，再執行一次。

測試：`python3 test_auto_clear.py`（用暫時的家目錄，不會動到你的設定）。

[MIT](LICENSE)
