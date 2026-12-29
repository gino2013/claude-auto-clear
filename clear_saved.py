# Clicking the broom on the status bar opens clear-saved/index.html: tokens saved by clearing, from when to when (an estimate).
# Saved = per clear, the tokens each reply no longer carries compared with compacting x replies in the chat that followed
# (up to its first compaction).
# Usage: the `cleared` hook calls `log <terminal>` (hook input on stdin); the button calls `page`; `test` checks itself.
import glob, json, os, re, sys, time
from datetime import datetime

D = os.path.expanduser("~/.claude/clear-saved")

# US$ per million tokens: (input, cache read), from platform.claude.com/docs/en/about-claude/pricing (2026-12-29)
# ponytail: models not listed are priced as Opus; add them when used
PRICE = {"claude-opus-5-6": (4, .2), "claude-sonnet-5-6": (2, .1)}

def scan(path):
    """(tokens when cleared, saved per reply, replies before the first compaction, tokens they carried, input US$, US$ per extra token carried)"""
    ctx = post = 0
    ids, compacted = {}, False
    for line in open(path, encoding="utf-8", errors="replace"):
        if '"usage"' not in line and "compact_boundary" not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("isSidechain"):
            continue
        if e.get("subtype") == "compact_boundary":
            post, compacted = e.get("compactMetadata", {}).get("postTokens") or post, True
        elif e.get("type") == "assistant":
            u = e["message"].get("usage") or {}
            n = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            ctx = n or ctx
            if n and not compacted:
                full, read = PRICE.get(e["message"].get("model"), PRICE["claude-opus-5-6"])
                w, w1h = u.get("cache_creation_input_tokens") or 0, (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
                usd = (u.get("input_tokens") or 0) * full + (w - w1h) * full * 1.25 + w1h * full * 2 + (u.get("cache_read_input_tokens") or 0) * read
                ids[e["message"].get("id")] = (n, usd / 1e6, read / 1e6)
    # ponytail: never compacted, so guess the summary at 12%; measure again if summary sizes change
    return ctx, post or ctx * 0.12, len(ids), *(sum(v[i] for v in ids.values()) for i in range(3))

def start(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.search(r'"timestamp":"([^"]+)Z"', line)
            if m:
                return datetime.fromisoformat(m[1] + "+00:00").timestamp()
    return 0

def total(rows, cached):
    """rows: [(cleared at, terminal, cleared transcript)] -> {terminal: [clears, tokens saved, replies, tokens used, US$ used, US$ saved]}"""
    out, used, starts = {}, set(), {}
    for t, pane, old in rows:
        r = out.setdefault(pane, [0] * 6)
        r[0] += 1
        if not os.path.exists(old):
            continue
        # the chat that followed: same folder, started within 2 minutes of the clear, the first not taken by another clear
        # ponytail: two terminals of one account cleared seconds apart may swap; the total barely changes
        new = []
        for p in glob.glob(os.path.dirname(old) + "/*.jsonl"):
            if p != old and p not in used and os.path.getmtime(p) >= t - 5:
                if p not in starts:
                    starts[p] = start(p)
                if -5 <= starts[p] - t <= 120:
                    new.append((starts[p], p))
        if new:
            p = min(new)[1]
            used.add(p)
            less, (_, _, n, used_tokens, usd, rate) = cached(old)[1], cached(p)
            for i, x in enumerate((less * n, n, used_tokens, usd, less * rate), 1):
                r[i] += x
    return out

def language():
    try:
        with open(os.path.expanduser("~/.cache/herdr-quota-bar/lang")) as f:  # picked on herdr-quota-bar
            lang = f.read().strip()
    except OSError:
        lang = ""
    return lang if lang in ("zh", "en") else "zh" if os.environ.get("LANG", "").startswith("zh") else "en"

def page():
    try:
        rows = [(float(t), pane, p) for t, pane, p in (l.rstrip("\n").split("\t") for l in open(D + "/log.tsv"))]
    except FileNotFoundError:  # nothing cleared yet
        rows = []
    rows.sort()
    try:
        cache = json.load(open(D + "/cache.json"))
    except (OSError, ValueError):
        cache = {}
    def cached(p):
        m = os.path.getmtime(p)
        if cache.get(p, [0])[0] != m or len(cache[p][1]) != 6:
            cache[p] = [m, scan(p)]
        return cache[p][1]
    out = total(rows, cached)
    n, s, k, now, usd, less = (sum(r[i] for r in out.values()) for i in range(6))
    f = lambda t: time.strftime("%Y/%m/%d %H:%M", time.localtime(t))
    lang = language()
    since = rows[0][0] if rows else time.time()
    if lang == "zh":
        fmt = lambda x: f"{x/10000:,.0f} 萬" if x >= 1e5 else f"{x/1000:,.0f}k"
        title, head, saved, span = "清理省下的 token", "目前總共節省", f"約 {fmt(s)} token", f"{f(since)} 到 {f(time.time())}"
        counts, columns = f"所有窗格共清 {n} 次，清完後回覆 {k} 次", ("窗格", "清理次數", "清完後回覆", "省下 token")
        note = "這是估計值：和「不清、改用壓縮」相比，每次回覆少帶的摘要 × 回覆次數。大多是快取讀取的 token，扣額度比一般 token 少，不能直接換算成額度。"
    else:
        fmt = lambda x: f"{x/1e6:,.1f}M" if x >= 1e6 else f"{x/1000:,.0f}k"
        title, head, saved, span = "Tokens saved by clearing", "Saved so far", f"about {fmt(s)} tokens", f"{f(since)} to {f(time.time())}"
        counts, columns = f"{n} clears in all terminals, {k} replies after them", ("Terminal", "Clears", "Replies after", "Tokens saved")
        note = ("An estimate against compacting instead of clearing: the summary each reply no longer carries x the number of replies. "
                "Most of it is cache reads, which cost less quota than other tokens, so it does not convert to quota directly.")
    trs = "".join(f'<tr id="{p}"><td>{p}<td>{r[0]}<td>{r[2]}<td>{fmt(r[1])}' for p, r in sorted(out.items(), key=lambda x: -x[1][1]))
    ths = "".join(f"<th>{x}" for x in columns)
    html = f"""<!doctype html><html lang="{'zh-Hant' if lang == 'zh' else 'en'}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>🧹 {title}</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.6 system-ui;max-width:32rem;margin:3rem auto;padding:0 1rem}}b{{font-size:2.6rem}}table{{width:100%;border-collapse:collapse}}td,th{{padding:.3rem;text-align:right;border-bottom:1px solid #8884}}td:first-child,th:first-child{{text-align:left}}tr:target{{background:#fc06}}</style>
<h1>🧹 {head}</h1><p><b>{saved}</b><p>{span}<br>{counts}
<table><tr>{ths}</tr>{trs}</table>
<p><small>{note}</small></html>"""
    # the Herdr popup (broom/) reads this
    data = {"saved": fmt(s), "lang": lang, "from": f(since), "to": f(time.time()), "clears": n, "replies": k, "tokens": [now + s, now, s],
            "before": fmt(now + s), "now": fmt(now), "percent": round(100 * s / (now + s)) if now + s else 0,
            "usd": [round(x, 2) for x in (usd + less, usd, less)],
            "panes": [{"id": p, "clears": r[0], "replies": r[2], "tokens": r[1], "used": r[3], "saved": fmt(r[1]), "before": fmt(r[3] + r[1]), "now": fmt(r[3]), "usd": round(r[5], 2)} for p, r in sorted(out.items(), key=lambda x: -x[1][1])]}
    for name, text in (("cache.json", json.dumps(cache)), ("data.json", json.dumps(data)), ("index.html", html)):
        tmp = f"{D}/{name}.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as h:
            h.write(text)
        os.replace(tmp, f"{D}/{name}")

def test():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        def w(name, items):
            with open(f"{d}/{name}.jsonl", "w") as h:
                for i, x in enumerate(items):
                    e = {"timestamp": "2026-01-01T00:00:0%dZ" % i}
                    e.update({"subtype": "compact_boundary", "compactMetadata": {"postTokens": 9000}} if x == "c" else
                             {"type": "assistant", "message": {"id": x, "usage": {"input_tokens": 100000}}})
                    h.write(json.dumps(e, separators=(",", ":")) + "\n")
            return f"{d}/{name}.jsonl"
        old, new = w("old", ["a"]), w("new", ["a", "a", "b", "c", "d"])
        near = lambda a, b: len(a) == len(b) and all(abs(x - y) < 1e-6 for x, y in zip(a, b))
        assert near(scan(new), (100000, 9000, 2, 200000, .8, 4e-7))  # one reply counts once, nothing after a compaction
        t = start(new)
        assert near(total([(t - 3, "t1", old)], scan)["t1"], [1, 24000, 2, 200000, .8, .0048])
        assert total([(t - 300, "t1", old)], scan) == {"t1": [1, 0, 0, 0, 0, 0]}  # cleared and not used since
    print("ok")

if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    if sys.argv[1] == "log":
        with open(D + "/log.tsv", "a") as h:
            h.write(f"{time.time():.0f}\t{sys.argv[2]}\t{json.load(sys.stdin).get('transcript_path', '')}\n")
    elif sys.argv[1] == "page":
        page()
    else:
        test()
