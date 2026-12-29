import { View, div, image } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { exec, theme, checking, props, focused, openOverlay, spaces, panes, shared } from "herdr";

const GREEN = "#7ee081";
let dataLang;  // from data.json, for when there is no quota bar
const isZh = () => (shared("lang") || dataLang) !== "en";  // the language picked on the quota bar
const count = n => isZh() ? (n >= 1e5 ? `${Math.round(n / 1e4).toLocaleString("en-US")} 萬` : `${(n / 1e4).toFixed(1)} 萬`) : n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : `${Math.round(n / 1000)}K`;
const logo = size => image("mods/broom/broom.png").size(size);

// The name on the terminal's tab, by the same rule as the tab bar: one the person gave, else the program's title.
function tabName(terminal) {
  const pane = panes().find(p => p.terminal === terminal);
  if (!pane) return isZh() ? `已關掉的分頁（${terminal}）` : `closed tab (${terminal})`;
  const tab = spaces().flatMap(s => s.tabs).find(x => x.id === pane.tab);
  const title = (pane.title ?? "").replace(/^[^\p{L}\p{N}]+/u, "").trim();
  return pane.name || (tab?.named && tab.name !== pane.program?.name ? tab.name : title || tab?.name) || terminal;
}

// How many tokens /clear has saved, per terminal. The numbers come from ~/.claude/clear_saved.py.
export default class Broom extends View {
  // The button keeps the numbers ready, so the popup shows them at once and then looks again.
  init(_props, cx) {
    if (checking()) return;
    this.data = props()?.data;
    dataLang = this.data?.lang;
    this.load(cx);
    if (!props()?.popup) cx.timer.every(60000, cx => this.load(cx));
  }

  load(cx) {
    cx.spawn(async cx => {
      try {
        const r = await exec("sh", ["-c", 'python3 "$HOME/.claude/clear_saved.py" page && cat "$HOME/.claude/clear-saved/data.json"'], { timeout: 20000 });
        if (r.code !== 0) throw new Error(r.stderr);
        this.data = JSON.parse(r.stdout);
        dataLang = this.data.lang;
      } catch { this.failed = true; }
      cx.notify();
    });
  }

  // In the bottom bar: a button that opens the popup.
  button() {
    if (!this.data?.clears) return div();  // nothing saved yet: no button
    const t = theme();
    return h_flex().size_full().items_center().bg(t.chrome).border_t(1).border_color(t.border)
      .child(h_flex().id("open").w(108).justify_center().gap(4).items_center().rounded(4).border(1).border_color(t.border).text_size(12).text_color(t.muted)
        .on_click(() => openOverlay({ mod: "broom", props: { popup: true, data: this.data, terminal: focused()?.terminal }, kind: "popup", width: 340, height: 600 }))
        .child(logo(14)).child(isZh() ? "看總共省多少" : "Total saved"));
  }

  render() {
    if (!props()?.popup) return this.button();
    const t = theme(), d = this.data, top = d?.panes[0]?.tokens || 1, zh = isZh();
    const small = text => div().text_color(t.muted).text_size(12).child(text);
    const num = (text, size, color) => div().font_family("Helvetica Neue").font_bold().text_size(size).text_color(color ?? t.foreground).child(text);
    const usd = n => `US$${n.toFixed(2)}`;
    const row = (label, tokens, money, color) => h_flex().items_center().py(4).border_t(1).border_color(t.border)
      .child(div().w(84).text_color(color ?? t.muted).child(label))
      .child(h_flex().w(124).justify_end().child(num(tokens, 17, color)))
      .child(h_flex().w(104).justify_end().child(num(money, 17, color)));
    const box = v_flex().size_full().p(14).gap(10).bg(t.popover).text_size(14)
      .child(h_flex().gap(6).items_center().child(logo(24)).child(div().font_bold().text_size(17).child(zh ? "清理總共省下" : "Saved by clearing")));
    if (!d) return box.child(small(this.failed ? (zh ? "讀不到資料" : "Could not read the numbers") : (zh ? "計算中…" : "Counting…")));
    return box
      .child(num(zh ? `省 ${d.percent}%` : `${d.percent}% saved`, 28, GREEN))
      .child(v_flex()
        .child(h_flex().pb(4)
          .child(div().w(84))
          .child(h_flex().w(124).justify_end().child(small("Token")))
          .child(h_flex().w(104).justify_end().child(small(zh ? "照 API 價" : "At API prices"))))
        .child(row(zh ? "原本要用" : "Without", count(d.tokens[0]), usd(d.usd[0])))
        .child(row(zh ? "實際用了" : "Used", count(d.tokens[1]), usd(d.usd[1])))
        .child(row(zh ? "省下" : "Saved", count(d.tokens[2]), usd(d.usd[2]), GREEN)))
      .child(v_flex().gap(2)
        .child(small(`${d.from} ${zh ? "到" : "to"} ${d.to}`))
        .child(small(zh ? `所有分頁共清 ${d.clears} 次，清完後回覆 ${d.replies} 次` : `${d.clears} clears in all tabs, ${d.replies} replies after them`)))
      .child(v_flex().id("panes").gap(10).flex_1().min_h(0).overflow_y_scroll().children(d.panes.map(p => v_flex().gap(3)
        .child(h_flex().gap(8).justify_between().items_center()
          .child(div().flex_1().min_w(0).truncate().font_bold().child(tabName(p.id) + (p.id === props()?.terminal ? (zh ? "（這個分頁）" : " (this tab)") : "")))
          .when(p.replies > 0, el => el.child(num(`${zh ? "省" : "saved"} ${count(p.tokens)}`, 15, GREEN)).child(num(usd(p.usd), 15, GREEN))))
        .child(div().w(Math.max(4, Math.round(300 * p.tokens / top))).h(5).rounded(3).bg(GREEN))
        .child(small(p.replies
          ? (zh ? `原本 ${count(p.used + p.tokens)} → 實際 ${count(p.used)} · 清 ${p.clears} 次` : `${count(p.used + p.tokens)} → ${count(p.used)} · ${p.clears} clears`)
          : (zh ? `清 ${p.clears} 次，清完還沒接著用` : `${p.clears} clears, not used since`))))))
      .child(small(zh ? "估計值：和改用壓縮相比，只算輸入。用 API 計費，大約就是少付這些；用月費方案，月費不變，省的是用量。"
        : "Estimate against compacting instead, input only. On API billing this is about what you save; on a monthly plan the price stays the same and you save usage."));
  }
}
