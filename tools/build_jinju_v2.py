#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_jinju_v2.py — 用原著全文（130 回）重建金句库，生成 drama/jinju.html

金句來源（全部逐字取自原著，可回查）：
    drama/src/yuanzhu-130.json     130 回全文（去空白，供檢索）
    drama/src/yuanzhu-quotes.json  原文引號句（1,474 條去重）
    drama/src/yuanzhu-themes.json  十大主題句庫（含回次）

與 v1 的差別：
    v1 取自問答頁的「原文名句」欄位，回次由二手整理而來，與原著錯開一位。
    v2 一律以原著回次為準。
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "drama" / "src"
OUT = ROOT / "drama" / "jinju.html"
PREFIX = "../"

NAV = [
    ("index.html", "首頁"), ("chapters/000.html", "股路不归問答"), ("phenomena.html", "現象索引"),
    ("checklist.html", "自檢表"), ("framework.html", "框架"), ("mapping.html", "三層映射"),
    ("acts.html", "六幕"), ("gudao/000.html", "股道問答"), ("drama/index.html", "短劇改編"),
    ("dc-kb.html", "DC知識庫"), ("kb.html", "知識庫檢索"),
]

# ---------- 12 條人物判詞（改寫；括號為原著回次）----------
PANCI = [
    ("王红军", "機構操盤手・雙面人格",
     "刀在手中，義在錢前。\n殺得盡對手，殺不盡自己的心。",
     "第 1、13 回", "1、2、9、11、36、180"),
    ("王老实", "父親・道義基石",
     "一袋錢搭在肩膀上，人長錢短。\n他這輩子沒碰過股票，卻看懂了全部。",
     "第 1、9、11 回", "3、13、56、87"),
    ("王秀蓮", "二姐・情感錨點",
     "她不懂 K 線，只記得正月初五。\n一碗麵兩個蛋，是她能給的全部戰場。",
     "第 8、9 回（他給父親擀麵條）", "4、14、38、56、87"),
    ("小周", "技術創世・術的一端",
     "他能剝離所有噪聲，\n唯獨剝不掉自己寫的那把刀。",
     "第 8 回（工具與工具之魂）", "29–31、36、40、165"),
    ("老胡", "首席風控・壓艙石",
     "他守住每一條線，\n卻守不住人心往貪裡走。",
     "第 26、37 回", "12、23、33、55、88"),
    ("山子", "主力交易員・尖刀",
     "他信盤感勝過規則，\n市場只用一次回撤，就教會他什麼叫怕。",
     "第 33 回", "4、12、23、34、44"),
    ("小马", "輿情操盤手",
     "他知道故事能拉動行情，\n也知道故事最後會吃掉講故事的人。",
     "第 76、93 回", "7、19、52–53、58"),
    ("阿凯", "助理・內鬼",
     "第一筆錢到手那天，他已經不是自己了。\n他賣的不是情報，是回家的路。",
     "第 37、118 回", "11、18、28、41、46–51"),
    ("林知秋", "稽查・法理線",
     "她手裡的尺量得出違規，量不出人心。\n她追得上證據，追不上貪婪。",
     "第 41、93 回", "5、9、20、35、45、71"),
    ("凯恩", "跨境資本・終極反派",
     "他不恐懼，因為他製造恐懼。\n他不貪婪，因為他收割貪婪。",
     "第 26 回（恐惧是天性）", "5、25、39、52、78、178"),
    ("陈老太", "散戶錨點",
     "她把養老的錢交給了故事，\n故事沒有還她。",
     "第 18、24 回", "1、8、21、65、75–77"),
    ("陈默", "量化外包工程師・證人",
     "他只寫了一段套利代碼，\n卻在裡面看見了自己的指紋。",
     "第 13 回（資金進出在指標之前）", "151、155、160、164、175"),
]

# ---------- 六篇讖語（原文直引，回次已對照原著校準）----------
CHEN = [
    ("第一篇", "離塬入城・盤感識莊", "1–30",
     "「我有个习惯，每次大战结束，我总是想去散户最多的证券大厅转转，我不知道为什么，但是我有这个习惯。」",
     "第 6 回", "—— 王红军隔著玻璃看散戶大廳，出處就在這裡。這句是全劇的方法論。"),
    ("第二篇", "數智啟元・代碼刀鋒", "31–60",
     "「我们就是操纵市场价格的人，我们的资金进出是发生在技术指标之前。」",
     "第 13 回", "—— 給凱恩說；或讓王红军在深夜獨白時說半句，然後自己否掉。"),
    ("第三篇", "跨市狂瀾", "61–90",
     "「这样没有命的往下跌，带来的不是机会而是恐惧，你能不能把握一下那些要被你害死的人的心理反应啊。」",
     "第 23 回", "—— 陳老太爆倉後，王红军對著盤面說。這是全劇唯一一次他情緒失控。"),
    ("第四篇", "混沌荒原", "91–120",
     "「从心理上的攻击一直到情绪上的操纵，直至在你的灵魂深处造成刻骨铭心地打击。」",
     "第 93 回", "—— 荒原段落的核心；加密市場就是把這句話工業化。"),
    ("第五篇", "暗莊潛行", "121–150",
     "「这些可爱的经济学家和股评人士正好用他们善良的良…」（原文此處有缺字／串頁，核心語意完整）",
     "第 76 回", "—— 偽市值管理的全部邏輯，一句話說完。給凱恩。"),
    ("第六篇", "黑箱高頻", "151–180",
     "「股市上人们追求的是群体安全感，而不是独立自主的见解。」",
     "第 121 回", "—— 終章判詞。ETF 與量化的群體安全感，正是黑箱的溫床。"),
]

# ---------- 場景對照 ----------
SCENES = [
    ("兇手的第一課", "有能力调控这些人的情绪，能够操纵投资人的情绪你就能让他干你最需要他干的事情", "第 26 回",
     "王红军（第 16 集拆解舊莊手法時）", "判定：他說得出口，因為他做得到；他做完之後會沉默"),
    ("洗盤・震出浮籌", "散户恐慌性抛盘一出来，就像山洪暴发一样", "第 2 回",
     "山子（興奮）", "反派腔調交給隊友，觀眾才知道這行多冷"),
    ("派發・留逃生口", "善良的人们永远也不会明白，最后的这种上涨就是为了刺激他们那种欲望而设的陷阱", "第 18 回",
     "王红军（低聲，對著空盤面）", "判詞：他知道陷阱，卻只能放慢派發"),
    ("看散戶大廳", "我有个习惯，每次大战结束，我总是想去散户最多的证券大厅转转", "第 6 回",
     "王红军（對林知秋解釋自己的習慣）", "這句讓「隔玻璃看人」有了出處"),
    ("稽查上門", "你要是劝他们注意风险，他们就会教育你", "第 47 回",
     "林知秋（苦笑）", "證詞：連稽查都勸不動，法理線的無力感"),
    ("內鬼第一次收錢", "这好比一个小偷，你要偷偷摸摸地离开，很容易被人抓住", "第 117 回",
     "阿凯（心裡）", "證詞：他自己知道回不去了"),
    ("輿情造勢", "人们的热情一旦消退整个操纵计划就很容易失败", "第 95 回",
     "小马（覆述凱恩的話）", "反用：把敵人的方法論念出來"),
    ("資方逼槓桿", "谁坚持到最后谁就是赢家，这是心理的较量", "第 5 回",
     "出資方（談判桌）", "反用：同一句話，甲方說出來就是催命"),
    ("陳老太爆倉", "这样没有命的往下跌，带来的不是机会而是恐惧", "第 23 回",
     "陳老太（對著手機）", "證詞：她複述的是自己的葬禮"),
    ("風控會議", "化繁为简，安全赚钱", "序・前言", "老胡（白板前，第 24 集理念課）", "全劇唯一的「正」金句，適合做片頭字幕"),
    ("凱恩登場", "恐惧对人类来说，是天性，没有人完全能够丢弃这些天性", "第 26 回", "凱恩（英文，字幕）", "反派判詞，一次講完他的商業模式：他賣的不是策略，是恐懼"),
    ("書齋・工具之魂", "西方的统计学只是一个量化的工具", "第 8 回",
     "小周（第 31 集立項，討論「系統的靈魂」）", "全劇技術線的底本：工具中性，人決定善惡"),
]

THEMES = [
    ("道與術", ["工具", "技术", "武器", "刀", "软件", "程序", "模型", "算法"]),
    ("親情與鄉土", ["父亲", "姐姐", "家", "窑洞", "煤油灯", "老家", "生日", "陕西", "面条"]),
    ("恐懼", ["恐惧", "害怕", "恐慌", "不敢"]),
    ("貪婪", ["贪婪", "贪", "欲望", "利欲"]),
    ("消息與輿論", ["消息", "谣言", "股评", "报纸", "电视", "媒体", "专家"]),
    ("莊家與操縱", ["庄家", "坐庄", "操纵", "主力", "控盘", "筹码"]),
    ("紀律與風控", ["止损", "纪律", "风险", "仓位", "安全", "规则"]),
    ("散戶與虧損", ["散户", "老头", "老太太", "养老", "老百姓", "亏损", "可怜"]),
    ("法與監管", ["监管", "违规", "违法", "查处", "调查", "法律", "政策"]),
    ("終局與輪迴", ["结束", "离开", "空", "宿命", "轮回", "市场永远", "命"]),
]


def clean(t: str) -> str:
    return re.sub(r"\s+", "", t)


def shell(title: str, desc: str, body: str) -> str:
    nav = "".join(
        f'<a href="{PREFIX}{h}"{" class=active" if lab == "短劇改編" else ""}>{lab}</a>'
        for h, lab in NAV)
    nav += (f'<a class="switch" href="{PREFIX}orig/index.html"'
            ' title="切換到原版（尖問＋透答＋照見）">📖 原版</a>')
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:image" content="https://judickzhu.github.io/guhai/og.png">
<meta property="og:url" content="https://judickzhu.github.io/guhai/drama/jinju.html">
<meta name="twitter:card" content="summary_large_image">
<script>var PREFIX = "{PREFIX}";</script>
<link rel="stylesheet" href="{PREFIX}style.css?v=3">
<script src="{PREFIX}search-data.js?v=3" defer></script>
<script src="{PREFIX}auth.js?v=3"></script>
<script src="{PREFIX}app.js?v=3" defer></script>
<link rel="stylesheet" href="{PREFIX}dc-sister/dc-sister.css">
<script src="{PREFIX}dc-sister/iconify-icon.min.js"></script>
<script src="{PREFIX}dc-sister/kb-data.js?v=22"></script>
<script src="{PREFIX}dc-sister/zh-map.js"></script>
<script src="{PREFIX}dc-sister/kb-books.js"></script>
<script src="{PREFIX}dc-sister/dc-sister.js?v=85"></script>
<style>
 main{{max-width:920px;margin:0 auto;padding:0 18px 80px}}
 h2{{margin-top:2.2em;border-bottom:1px solid var(--line,#e5e5e5);padding-bottom:.3em}}
 .pc{{border:1px solid var(--line,#e3e3e3);border-left:4px solid #b08a3e;border-radius:0 10px 10px 0;
      padding:.9em 1.1em;margin:1em 0;background:rgba(190,160,70,.05)}}
 .pc b{{font-size:1.05em}}
 .pc .ver{{white-space:pre-line;font-size:1.02em;line-height:1.85;margin:.45em 0 .5em;color:#333}}
 .pc .src{{color:#999;font-size:.82em}}
 .tablewrap{{overflow-x:auto}}
 table{{border-collapse:collapse;width:100%;font-size:.9em}}
 th,td{{border:1px solid var(--line,#e0e0e0);padding:.5em .6em;vertical-align:top;text-align:left}}
 th{{background:rgba(128,128,128,.10);white-space:nowrap}}
 .cnt{{color:#888;font-size:.85em}}
 details{{margin:.7em 0;border:1px solid var(--line,#e3e3e3);border-radius:8px;padding:.5em .9em}}
 summary{{cursor:pointer;font-weight:600}}
 .q{{padding:.32em 0;border-bottom:1px dashed rgba(128,128,128,.18);font-size:.92em;line-height:1.6}}
 .q i{{color:#999;font-style:normal;font-size:.84em;margin-right:.5em}}
 .rule{{padding:.85em 1.1em;border-radius:10px;background:rgba(128,128,128,.08);margin:1.2em 0;font-size:.95em;line-height:1.8}}
</style>
</head>
<body>
<header>
  <div class="brand"><a href="{PREFIX}index.html">股海雙書</a></div>
  <nav>{nav}</nav>
  <div class="search">
    <input type="search" id="q" placeholder="搜尋 252 篇問答…" oninput="searchSite(this.value)" autocomplete="off">
    <div id="search-results"></div>
  </div>
  <div class="tools">
    <button onclick="setSize('s')" title="小字">A-</button>
    <button onclick="setSize('m')" title="中字">A</button>
    <button onclick="setSize('l')" title="大字">A+</button>
    <button onclick="toggleTheme()" title="夜間模式">◐</button>
  </div>
</header>
<main>{body}</main>
<footer>
  <p>原著：王新平　·　改編：DCOGAI 研發團隊</p>
  <p>免責與合規：本頁金句逐字引自《股路不归》原文，僅供劇本改編與風險教育使用；劇本情節為藝術虛構，不構成任何投資建議。投資有風險，入市須謹慎。</p>
</footer>
</body>
</html>
"""


def main() -> None:
    quotes = json.load(open(SRC / "yuanzhu-quotes.json", encoding="utf-8"))
    themes = json.load(open(SRC / "yuanzhu-themes.json", encoding="utf-8"))
    full = json.load(open(SRC / "yuanzhu-130.json", encoding="utf-8"))
    total_quotes = sum(len(v) for v in themes.values())

    panci_html = "".join(
        f'<div class="pc"><b>{html.escape(w)}</b>　<span class="cnt">{html.escape(role)}</span>'
        f'<div class="ver">{html.escape(ver)}</div>'
        f'<div class="src">原著依據：{html.escape(src)}　·　建議出現集數：{html.escape(eps)}</div></div>'
        for w, role, ver, src, eps in PANCI)

    chen_rows = "".join(
        f'<tr><td>{a}<br><span class="cnt">{b}</span></td><td>{c}</td>'
        f'<td><q>{html.escape(q.strip("「」"))}</q><br><span class="cnt">{src}</span></td>'
        f'<td class="cnt">{html.escape(note)}</td></tr>'
        for a, b, c, q, src, note in CHEN)

    scene_rows = "".join(
        f'<tr><td>{html.escape(sc)}</td>'
        f'<td><q>{html.escape(q)}</q><br><span class="cnt">{src}</span></td>'
        f'<td>{html.escape(who)}</td><td class="cnt">{html.escape(note)}</td></tr>'
        for sc, q, src, who, note in SCENES)

    lib = []
    for name, _ in THEMES:
        items = themes.get(name, [])
        if not items:
            continue
        body = "".join(
            f'<div class="q"><i>第 {r["ch"]} 回</i>{html.escape(r["text"])}</div>'
            for r in items)
        lib.append(f'<details><summary>{name} <span class="cnt">（{len(items)} 條）</span></summary>{body}</details>')

    body = f"""<article>
<h1>金句庫 → 劇本用法（原著全文重建版）</h1>
<p class="meta" style="color:#888">
原著：王新平　·　改編：DCOGAI 研發團隊<br>
來源：<b>原著全文本 130 回、257,767 字</b>　·　引號句 {len(quotes)} 條　·　主題句 {total_quotes} 條
</p>

<div class="rule" style="border-left:4px solid #3a7d44">
<b>這一版是重做的。</b>
前版取自問答頁的「原文名句」欄位，回次由二手整理而來，與原著<b>系統性錯開一位</b>。
本版一律回原著全文重新抽取，每條都標了真實回次，可逐字回查。
</div>

<div class="rule">
<b>原著金句不能直接塞進主角嘴裡。</b><br>
原著是第一人稱莊家自白——「我操控你」「我最喜歡聽哀樂」「講故事就能收割」。
劇本的主角卻是一個有底線的機構操盤手。直接引用，等於把他寫成原著裡那個惡莊，人物就塌了。<br><br>
三種合法用法：<br>
① <b>反用</b>　—— 交給反派（凱恩）或隊友的「反派腔」。<br>
② <b>判詞</b>　—— 作者視角，片頭／片尾字幕卡。<br>
③ <b>證詞</b>　—— 交給被收割的人（陳老太、阿凱、陳默）。
</div>

<h2>一、十二條人物判詞</h2>
<p class="cnt">改寫自原文，不是原句直引；改寫是為了讓它從「莊家自白」變成「命運預言」。</p>
{panci_html}

<h2>二、六篇讖語（原文直引）</h2>
<p class="cnt">每篇開頭 10 秒用，字幕卡形式，作者視角。六條出處已逐條對照原著校準。</p>
<div class=tablewrap><table>
<thead><tr><th>篇</th><th>集數</th><th>原文金句</th><th>用法</th></tr></thead>
<tbody>{chen_rows}</tbody></table></div>

<h2>三、場景對照：哪一句、給誰說</h2>
<div class=tablewrap><table>
<thead><tr><th>場景</th><th>原文金句</th><th>誰說</th><th>用法</th></tr></thead>
<tbody>{scene_rows}</tbody></table></div>

<h2>四、十個主題的金句庫（{total_quotes} 條，按主題摺疊）</h2>
<p class="cnt">全部逐字取自原著 130 回；同一句可能歸入多個主題。</p>
{''.join(lib)}

<h2>五、怎麼把金句變成台詞</h2>
<ol>
<li><b>砍到 20 字以內。</b>原文多為 40–80 字長句，直念會像旁白。只留最鋒利的那一個分句。</li>
<li><b>加一個動作。</b>金句不能空口說。讓說話的人同時在做某件事（收盤、關燈、數錢、簽字），話才有重量。</li>
<li><b>每集最多一句。</b>180 集就是 180 句，已經足夠。多用一句，這部劇就從「電影」變成「金句集」。</li>
</ol>

<h2>六、原著檔位</h2>
<p class="cnt">
原著全文本 130 回（257,767 字、中位每回 1,827 字）已存檔為可檢索資料，
用於回次校準、原文比對與後續逐集引用。
</p>
</article>"""

    OUT.write_text(shell("金句庫 → 劇本用法（原著全文重建版） · 《股路不歸》短劇改編",
                         "以原著 130 回全文重建金句庫：12 條人物判詞、六篇讖語、場景對照，與 10 個主題的原文金句檢索。",
                         body), encoding="utf-8")
    print(f"wrote drama/jinju.html（引號句 {len(quotes)}，主題句 {total_quotes}，判詞 {len(PANCI)}，場景 {len(SCENES)}）")


if __name__ == "__main__":
    main()