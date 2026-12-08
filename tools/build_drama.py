#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_drama.py — 生成「短劇改編」章節頁（drama/index.html、drama/ep001.html）

用法：
    python3 tools/build_drama.py

來源：
    drama/src/ep01-shotlist.md     第 1 集逐鏡拍攝腳本（40 鏡）
    drama/src/ep01-storyboard.md   第 1 集分段分鏡（12 段）
    drama/assets/ep01-animatic.mp4 節奏測試片

新增一集：把 md 放進 drama/src/，在 EPISODES 加一筆，再跑一次。
"""
import html
import re
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "drama" / "src"
OUT = ROOT / "drama"

NAV_ITEMS = [
    ("index.html", "首頁"),
    ("chapters/000.html", "股路不归問答"),
    ("phenomena.html", "現象索引"),
    ("checklist.html", "自檢表"),
    ("framework.html", "框架"),
    ("mapping.html", "三層映射"),
    ("acts.html", "六幕"),
    ("gudao/000.html", "股道問答"),
    ("drama/index.html", "短劇改編"),
    ("dc-kb.html", "DC知識庫"),
    ("kb.html", "知識庫檢索"),
]

EPISODES = [
    {
        "no": 1,
        "title": "刀已入手",
        "part": "第一篇　離塬入城・人工坐莊",
        "shots": 40,
        "seconds": 180,
        "page": "ep001.html",
        "src": "ep01-shotlist.md",
        "done": True,
        "note": "逐鏡腳本完成",
    },
    {"no": 2, "title": "授權與四人入組", "part": "第一篇　離塬入城・人工坐莊", "done": False},
    {"no": 3, "title": "第一筆試單", "part": "第一篇　離塬入城・人工坐莊", "done": False},
    {"no": 4, "title": "山子的虧損一課", "part": "第一篇　離塬入城・人工坐莊", "done": False},
    {"no": 5, "title": "稽查上門前", "part": "第一篇　離塬入城・人工坐莊", "done": False},
]

ACTS = [
    ("第一篇", "離塬入城・人工坐莊", "1–30", "人工坐莊的混亂年代、組隊、內鬼埋線、遇小周",
     "「一袋錢搭在肩膀上，人長錢短。」"),
    ("第二篇", "數智啟元・代碼刀鋒", "31–60", "DCOGAI 立項、數據污染攻防、反釣收證",
     "「刀是代碼，握刀的，永遠是人。」"),
    ("第三篇", "跨市狂瀾", "61–90", "商品、外盤、匯率；基差、流動性、槓桿",
     "「股票比的是人心，期貨比的是命。」"),
    ("第四篇", "混沌荒原", "91–120", "加密合約、插針、金錢豹立項、不下場",
     "「這裡沒有規則，只有獵手和獵物。」"),
    ("第五篇", "暗莊潛行", "121–150", "偽市值管理、研報、龍虎榜、大宗過橋",
     "「當莊家藏進量化黑箱，連盤口都不再說真話。」"),
    ("第六篇", "黑箱高頻", "151–180", "量化殼矩陣、訂單切片、ETF 聯動、陳默源碼",
     "「市場永不落幕，股路，不歸。」"),
]


# ---------- markdown → html（只支援本專案用到的語法） ----------
ALLOWED_TAGS = ("img", "a", "br", "b", "i", "em", "strong", "span", "p", "small", "figure", "figcaption")


def _protect_html(s: str):
    """把允许的 HTML 标签替换成占位符，避免被 escape。"""
    import re as _re
    slots = []

    def keep(m):
        slots.append(m.group(0))
        return f"\x00SLOT{len(slots)-1}\x00"

    s = _re.sub(r"</?(?:" + "|".join(ALLOWED_TAGS) + r")(?:\s[^>]*)?/?>", keep, s, flags=_re.I)
    return s, slots


def _restore_html(s: str, slots) -> str:
    import re as _re
    def back(m):
        return slots[int(m.group(1))]
    return _re.sub(r"\x00SLOT(\d+)\x00", back, s)


def inline(s: str) -> str:
    s, _slots = _protect_html(s)
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(https?://[^\s）)]+)", r'<a href="\1">\1</a>', s)
    return _restore_html(s, _slots)


def md_to_html(md: str) -> str:
    lines = md.split("\n")
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        s = ln.rstrip()

        # 原生 HTML 區塊（:::html ... :::）
        if s.strip() == ":::html":
            i += 1
            buf = []
            while i < len(lines) and lines[i].strip() != ":::":
                buf.append(lines[i])
                i += 1
            i += 1
            out.append("\n".join(buf))
            continue

        # 代碼塊
        if s.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(html.escape(lines[i], quote=False))
                i += 1
            i += 1
            out.append("<pre class=code>" + "\n".join(buf) + "</pre>")
            continue

        # 表格
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            head = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = "<div class=tablewrap><table><thead><tr>" + "".join(
                f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            for r in rows:
                t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table></div>")
            continue

        # 標題
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            i += 1
            continue

        # 分隔線
        if s == "---":
            out.append("<hr>")
            i += 1
            continue

        # 引用
        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(inline(lines[i].lstrip("> ").rstrip()))
                i += 1
            out.append("<blockquote>" + "<br>".join(buf) + "</blockquote>")
            continue

        # 有序清單
        if re.match(r"^\d+\.\s", s):
            buf = []
            while i < len(lines) and re.match(r"^\d+\.\s", lines[i]):
                buf.append(f"<li>{inline(re.sub(r'^\d+\.\s', '', lines[i]).rstrip())}</li>")
                i += 1
            out.append("<ol>" + "".join(buf) + "</ol>")
            continue

        # 無序清單
        if s.startswith("- "):
            buf = []
            while i < len(lines) and lines[i].startswith("- "):
                buf.append(f"<li>{inline(lines[i][2:].rstrip())}</li>")
                i += 1
            out.append("<ul>" + "".join(buf) + "</ul>")
            continue

        if s.strip() == "":
            i += 1
            continue

        out.append(f"<p>{inline(s)}</p>")
        i += 1
    return "\n".join(out)


# ---------- 站點外殼 ----------
def nav_html(prefix: str, active: str) -> str:
    items = []
    for href, label in NAV_ITEMS:
        a = f' class=active' if label == active else ""
        items.append(f'<a href="{prefix}{href}"{a}>{label}</a>')
    items.append(f'<a class="switch" href="{prefix}orig/index.html"'
                 ' title="切換到原版（尖問＋透答＋照見）">📖 原版</a>')
    return "".join(items)


def page(title: str, desc: str, slug: str, body: str, active: str) -> str:
    prefix = "../"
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
<meta property="og:url" content="https://judickzhu.github.io/guhai/drama/{slug}">
<meta name="twitter:card" content="summary_large_image">
<script>var PREFIX = "{prefix}";</script>
<link rel="stylesheet" href="{prefix}style.css?v=3">
<script src="{prefix}search-data.js?v=3" defer></script>
<script src="{prefix}auth.js?v=3"></script>
<script src="{prefix}app.js?v=3" defer></script>
<link rel="stylesheet" href="{prefix}dc-sister/dc-sister.css">
<script src="{prefix}dc-sister/iconify-icon.min.js"></script>
<script src="{prefix}dc-sister/kb-data.js?v=22"></script>
<script src="{prefix}dc-sister/zh-map.js"></script>
<script src="{prefix}dc-sister/kb-books.js"></script>
<script src="{prefix}dc-sister/dc-sister.js?v=85"></script>
<style>
 main{{max-width:920px;margin:0 auto;padding:0 18px 80px}}
 article h1{{margin:.6em 0 .3em}}
 article h2{{margin-top:1.8em;border-bottom:1px solid var(--line,#e5e5e5);padding-bottom:.3em}}
 article h3{{margin-top:1.6em}}
 .tablewrap{{overflow-x:auto;margin:1em 0}}
 table{{border-collapse:collapse;width:100%;font-size:.92em}}
 th,td{{border:1px solid var(--line,#e0e0e0);padding:.5em .6em;vertical-align:top;text-align:left}}
 th{{background:rgba(128,128,128,.10);white-space:nowrap}}
 pre.code{{background:#14161a;color:#d7e2e8;padding:14px 16px;border-radius:10px;overflow-x:auto;font-size:.85em;line-height:1.5}}
 code{{background:rgba(128,128,128,.16);padding:.12em .35em;border-radius:4px;font-size:.92em}}
 blockquote{{margin:1em 0;padding:.6em 1em;border-left:3px solid rgba(190,160,70,.8);background:rgba(190,160,70,.08);border-radius:0 8px 8px 0}}
 .video{{width:100%;max-width:420px;display:block;margin:1.2em auto;border-radius:12px;background:#000}}
 .kpi{{display:flex;flex-wrap:wrap;gap:10px;margin:1.2em 0}}
 .kpi div{{flex:1 1 130px;border:1px solid var(--line,#e0e0e0);border-radius:10px;padding:.7em .9em}}
 .kpi b{{display:block;font-size:1.35em;line-height:1.2}}
 .kpi span{{color:#888;font-size:.85em}}
 .epdone{{color:#2e7d32;font-weight:600}}
 .eptodo{{color:#999}}
 .dl{{line-height:2}}
</style>
</head>
<body>
<header>
  <div class="brand"><a href="{prefix}index.html">股海雙書</a></div>
  <nav>{nav_html(prefix, active)}</nav>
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
  <p>原著：王新平　·　整理：南嗥</p>
  <p>免責與合規：本內容為對王新平《股路不归》《股道》的解讀與教學整理，非投資建議；劇本與分鏡為藝術虛構，所有交易情節不構成任何投資建議，請勿模仿。投資有風險，入市須謹慎。</p>
</footer>
</body>
</html>
"""


def build_index() -> str:
    rows = []
    for ep in EPISODES:
        if ep.get("done"):
            rows.append(
                f'<tr><td>{ep["no"]}</td><td><a href="{ep["page"]}">{ep["title"]}</a></td>'
                f'<td>{ep["shots"]} 鏡 / {ep["seconds"]} 秒</td>'
                f'<td class="epdone">{ep["note"]}</td></tr>')
        else:
            rows.append(
                f'<tr><td>{ep["no"]}</td><td>{ep["title"]}</td><td>—</td>'
                f'<td class="eptodo">待製作</td></tr>')
    ep_table = ("<div class=tablewrap><table><thead><tr><th>集</th><th>標題</th>"
                "<th>規格</th><th>狀態</th></tr></thead><tbody>"
                + "".join(rows) + "</tbody></table></div>")

    act_rows = "".join(
        f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td><td>{html.escape(e)}</td></tr>'
        for a, b, c, d, e in ACTS)
    act_table = ("<div class=tablewrap><table><thead><tr><th>篇</th><th>名稱</th><th>集數</th>"
                 "<th>主線</th><th>收尾金句</th></tr></thead><tbody>"
                 + act_rows + "</tbody></table></div>")

    body = f"""<article>
<h1>《股路不歸》短劇改編</h1>
<p class="sub">原著：王新平　·　改編：DCOGAI 研發團隊　·　180 集 × 3 分鐘豎屏短劇</p>

<blockquote>本頁存檔的是「可拍攝的東西」：分鏡、逐鏡腳本、對白時間碼、生成提示詞、驗收指標。
不是觀後感，也不是大綱——是能直接投喂給生成器、或直接交給剪輯師的東西。</blockquote>

<div class="kpi">
  <div><b>180</b><span>集（六篇）</span></div>
  <div><b>180 秒</b><span>單集硬時長</span></div>
  <div><b>9:16</b><span>豎屏畫幅</span></div>
  <div><b>40</b><span>第 1 集鏡頭數</span></div>
</div>

<h2>已完成</h2>
{ep_table}

<h2>兩條 15 秒樣片 · 完善方案</h2>
<p>读後感片與成本片的實測診斷與重製腳本：A 片 25 刀（0.58 秒/刀）太快碎裂，B 片 5 刀（2.5 秒/刀）太慢發呆，
兩片共同的問題是「字是假的」——附逐段時間碼、刀數、亮度曲線與交付規格。</p>
<p class="dl"><a href="liangpian.html">→ 進入完善方案</a>　·　<a href="src/liangpian-fangan.md">Markdown</a></p>

<h2>180 集對白劇本（全集）</h2>
<p>180 集 × 3 分鐘豎屏，<b>一集一檔</b>。每集都是可拍攝的劇本：場次／景／特寫／對白／畫外音／括號提示，集首附「本集人物卡調用」，集末附取捨與改動說明。其中 <b>34 集</b>逐字改編自原著 130 回（集內標明〈原著依據〉原句），<b>146 集</b>為原創段（按人物定檔表創作，接續骨架）。</p>
<details open><summary>第一篇 離塬入城・人工坐莊　第 1–30 集（30 集）</summary>
<p class="dl">
<b>第 1 集</b>　<a href="gb001.html">刀已入手</a>　·　<a href="src/juben180/001-ju.md">md</a><br>
<b>第 2 集</b>　<a href="gb002.html">授权</a>　<span class="tag">原創</span>　·　<a href="src/juben180/002-ju.md">md</a><br>
<b>第 3 集</b>　<a href="gb003.html">第一笔试单</a>　·　<a href="src/juben180/003-ju.md">md</a><br>
<b>第 4 集</b>　<a href="gb004.html">山子的亏损一课</a>　<span class="tag">原創</span>　·　<a href="src/juben180/004-ju.md">md</a><br>
<b>第 5 集</b>　<a href="gb005.html">稽查的灯亮了</a>　<span class="tag">原創</span>　·　<a href="src/juben180/005-ju.md">md</a><br>
<b>第 6 集</b>　<a href="gb006.html">盤感</a>　·　<a href="src/juben180/006-ju.md">md</a><br>
<b>第 7 集</b>　<a href="gb007.html">阿婆</a>　·　<a href="src/juben180/007-ju.md">md</a><br>
<b>第 8 集</b>　<a href="gb008.html">浮盈</a>　·　<a href="src/juben180/008-ju.md">md</a><br>
<b>第 9 集</b>　<a href="gb009.html">上门</a>　<span class="tag">原創</span>　·　<a href="src/juben180/009-ju.md">md</a><br>
<b>第 10 集</b>　<a href="gb010.html">派發</a>　·　<a href="src/juben180/010-ju.md">md</a><br>
<b>第 11 集</b>　<a href="gb011.html">他早就知道</a>　·　<a href="src/juben180/011-ju.md">md</a><br>
<b>第 12 集</b>　<a href="gb012.html">愈罰愈留</a>　<span class="tag">原創</span>　·　<a href="src/juben180/012-ju.md">md</a><br>
<b>第 13 集</b>　<a href="gb013.html">別賺夜里睡不著的錢</a>　·　<a href="src/juben180/013-ju.md">md</a><br>
<b>第 14 集</b>　<a href="gb014.html">一碗麵</a>　·　<a href="src/juben180/014-ju.md">md</a><br>
<b>第 15 集</b>　<a href="gb015.html">谈判桌</a>　<span class="tag">原創</span>　·　<a href="src/juben180/015-ju.md">md</a><br>
<b>第 16 集</b>　<a href="gb016.html">懂殺戮，不等於選擇殺戮</a>　·　<a href="src/juben180/016-ju.md">md</a><br>
<b>第 17 集</b>　<a href="gb017.html">利空之夜</a>　·　<a href="src/juben180/017-ju.md">md</a><br>
<b>第 18 集</b>　<a href="gb018.html">第一筆錢</a>　·　<a href="src/juben180/018-ju.md">md</a><br>
<b>第 19 集</b>　<a href="gb019.html">反向佈局</a>　·　<a href="src/juben180/019-ju.md">md</a><br>
<b>第 20 集</b>　<a href="gb020.html">罗网</a>　<span class="tag">原創</span>　·　<a href="src/juben180/020-ju.md">md</a><br>
<b>第 21 集</b>　<a href="gb021.html">隔著玻璃</a>　·　<a href="src/juben180/021-ju.md">md</a><br>
<b>第 22 集</b>　<a href="gb022.html">人的极限</a>　<span class="tag">原創</span>　·　<a href="src/juben180/022-ju.md">md</a><br>
<b>第 23 集</b>　<a href="gb023.html">尖刀与安全带</a>　<span class="tag">原創</span>　·　<a href="src/juben180/023-ju.md">md</a><br>
<b>第 24 集</b>　<a href="gb024.html">两条路</a>　<span class="tag">原創</span>　·　<a href="src/juben180/024-ju.md">md</a><br>
<b>第 25 集</b>　<a href="gb025.html">软肋</a>　<span class="tag">原創</span>　·　<a href="src/juben180/025-ju.md">md</a><br>
<b>第 26 集</b>　<a href="gb026.html">離場窗口</a>　·　<a href="src/juben180/026-ju.md">md</a><br>
<b>第 27 集</b>　<a href="gb027.html">撤资</a>　<span class="tag">原創</span>　·　<a href="src/juben180/027-ju.md">md</a><br>
<b>第 28 集</b>　<a href="gb028.html">埋雷</a>　<span class="tag">原創</span>　·　<a href="src/juben180/028-ju.md">md</a><br>
<b>第 29 集</b>　<a href="gb029.html">看見那個人</a>　·　<a href="src/juben180/029-ju.md">md</a><br>
<b>第 30 集</b>　<a href="gb030.html">第一篇收束·第一笔大钱</a>　<span class="tag">原創</span>　·　<a href="src/juben180/030-ju.md">md</a><br>
</p></details>
<details><summary>第二篇 數智啟元・風暴誕生　第 31–60 集（30 集）</summary>
<p class="dl">
<b>第 31 集</b>　<a href="gb031.html">立项</a>　<span class="tag">原創</span>　·　<a href="src/juben180/031-ju.md">md</a><br>
<b>第 32 集</b>　<a href="gb032.html">裂痕</a>　<span class="tag">原創</span>　·　<a href="src/juben180/032-ju.md">md</a><br>
<b>第 33 集</b>　<a href="gb033.html">老胡的顾虑</a>　<span class="tag">原創</span>　·　<a href="src/juben180/033-ju.md">md</a><br>
<b>第 34 集</b>　<a href="gb034.html">山子的抵触</a>　<span class="tag">原創</span>　·　<a href="src/juben180/034-ju.md">md</a><br>
<b>第 35 集</b>　<a href="gb035.html">林知秋再访</a>　<span class="tag">原創</span>　·　<a href="src/juben180/035-ju.md">md</a><br>
<b>第 36 集</b>　<a href="gb036.html">V0.1</a>　<span class="tag">原創</span>　·　<a href="src/juben180/036-ju.md">md</a><br>
<b>第 37 集</b>　<a href="gb037.html">二期资金</a>　<span class="tag">原創</span>　·　<a href="src/juben180/037-ju.md">md</a><br>
<b>第 38 集</b>　<a href="gb038.html">老家来电</a>　<span class="tag">原創</span>　·　<a href="src/juben180/038-ju.md">md</a><br>
<b>第 39 集</b>　<a href="gb039.html">污染数据源</a>　<span class="tag">原創</span>　·　<a href="src/juben180/039-ju.md">md</a><br>
<b>第 40 集</b>　<a href="gb040.html">降噪</a>　<span class="tag">原創</span>　·　<a href="src/juben180/040-ju.md">md</a><br>
<b>第 41 集</b>　<a href="gb041.html">愧疚</a>　<span class="tag">原創</span>　·　<a href="src/juben180/041-ju.md">md</a><br>
<b>第 42 集</b>　<a href="gb042.html">模拟盘验收</a>　<span class="tag">原創</span>　·　<a href="src/juben180/042-ju.md">md</a><br>
<b>第 43 集</b>　<a href="gb043.html">实盘第一眼</a>　<span class="tag">原創</span>　·　<a href="src/juben180/043-ju.md">md</a><br>
<b>第 44 集</b>　<a href="gb044.html">试攻</a>　<span class="tag">原創</span>　·　<a href="src/juben180/044-ju.md">md</a><br>
<b>第 45 集</b>　<a href="gb045.html">跨境收款链</a>　<span class="tag">原創</span>　·　<a href="src/juben180/045-ju.md">md</a><br>
<b>第 46 集</b>　<a href="gb046.html">阿凯的抉择</a>　<span class="tag">原創</span>　·　<a href="src/juben180/046-ju.md">md</a><br>
<b>第 47 集</b>　<a href="gb047.html">摊牌之后</a>　<span class="tag">原創</span>　·　<a href="src/juben180/047-ju.md">md</a><br>
<b>第 48 集</b>　<a href="gb048.html">反釣</a>　·　<a href="src/juben180/048-ju.md">md</a><br>
<b>第 49 集</b>　<a href="gb049.html">假计划</a>　<span class="tag">原創</span>　·　<a href="src/juben180/049-ju.md">md</a><br>
<b>第 50 集</b>　<a href="gb050.html">盘中收证</a>　<span class="tag">原創</span>　·　<a href="src/juben180/050-ju.md">md</a><br>
<b>第 51 集</b>　<a href="gb051.html">阿凯的结局</a>　<span class="tag">原創</span>　·　<a href="src/juben180/051-ju.md">md</a><br>
<b>第 52 集</b>　<a href="gb052.html">舆论反扑</a>　<span class="tag">原創</span>　·　<a href="src/juben180/052-ju.md">md</a><br>
<b>第 53 集</b>　<a href="gb053.html">澄清</a>　·　<a href="src/juben180/053-ju.md">md</a><br>
<b>第 54 集</b>　<a href="gb054.html">V0.2</a>　<span class="tag">原創</span>　·　<a href="src/juben180/054-ju.md">md</a><br>
<b>第 55 集</b>　<a href="gb055.html">理念之争</a>　<span class="tag">原創</span>　·　<a href="src/juben180/055-ju.md">md</a><br>
<b>第 56 集</b>　<a href="gb056.html">回鄉</a>　·　<a href="src/juben180/056-ju.md">md</a><br>
<b>第 57 集</b>　<a href="gb057.html">新行情</a>　<span class="tag">原創</span>　·　<a href="src/juben180/057-ju.md">md</a><br>
<b>第 58 集</b>　<a href="gb058.html">游资联手</a>　<span class="tag">原創</span>　·　<a href="src/juben180/058-ju.md">md</a><br>
<b>第 59 集</b>　<a href="gb059.html">圈子流言</a>　<span class="tag">原創</span>　·　<a href="src/juben180/059-ju.md">md</a><br>
<b>第 60 集</b>　<a href="gb060.html">代码刀锋</a>　<span class="tag">原創</span>　·　<a href="src/juben180/060-ju.md">md</a><br>
</p></details>
<details><summary>第三篇 全域操盤・內外博弈　第 61–90 集（30 集）</summary>
<p class="dl">
<b>第 61 集</b>　<a href="gb061.html">另一个赌场</a>　<span class="tag">原創</span>　·　<a href="src/juben180/061-ju.md">md</a><br>
<b>第 62 集</b>　<a href="gb062.html">基差陷阱</a>　<span class="tag">原創</span>　·　<a href="src/juben180/062-ju.md">md</a><br>
<b>第 63 集</b>　<a href="gb063.html">跨市场迭代</a>　<span class="tag">原創</span>　·　<a href="src/juben180/063-ju.md">md</a><br>
<b>第 64 集</b>　<a href="gb064.html">要杠杆</a>　<span class="tag">原創</span>　·　<a href="src/juben180/064-ju.md">md</a><br>
<b>第 65 集</b>　<a href="gb065.html">陳老太開戶</a>　·　<a href="src/juben180/065-ju.md">md</a><br>
<b>第 66 集</b>　<a href="gb066.html">伦敦盘试探</a>　<span class="tag">原創</span>　·　<a href="src/juben180/066-ju.md">md</a><br>
<b>第 67 集</b>　<a href="gb067.html">跨品种联动</a>　<span class="tag">原創</span>　·　<a href="src/juben180/067-ju.md">md</a><br>
<b>第 68 集</b>　<a href="gb068.html">流动性陷阱</a>　<span class="tag">原創</span>　·　<a href="src/juben180/068-ju.md">md</a><br>
<b>第 69 集</b>　<a href="gb069.html">黄金与汇率</a>　<span class="tag">原創</span>　·　<a href="src/juben180/069-ju.md">md</a><br>
<b>第 70 集</b>　<a href="gb070.html">消息造勢</a>　·　<a href="src/juben180/070-ju.md">md</a><br>
<b>第 71 集</b>　<a href="gb071.html">跨境难题</a>　<span class="tag">原創</span>　·　<a href="src/juben180/071-ju.md">md</a><br>
<b>第 72 集</b>　<a href="gb072.html">压力测试</a>　<span class="tag">原創</span>　·　<a href="src/juben180/072-ju.md">md</a><br>
<b>第 73 集</b>　<a href="gb073.html">第一次试仓</a>　<span class="tag">原創</span>　·　<a href="src/juben180/073-ju.md">md</a><br>
<b>第 74 集</b>　<a href="gb074.html">夜盘惊魂</a>　<span class="tag">原創</span>　·　<a href="src/juben180/074-ju.md">md</a><br>
<b>第 75 集</b>　<a href="gb075.html">爆倉前夜</a>　·　<a href="src/juben180/075-ju.md">md</a><br>
<b>第 76 集</b>　<a href="gb076.html">紐約盤，強平潮</a>　·　<a href="src/juben180/076-ju.md">md</a><br>
<b>第 77 集</b>　<a href="gb077.html">善後</a>　·　<a href="src/juben180/077-ju.md">md</a><br>
<b>第 78 集</b>　<a href="gb078.html">连环跨市</a>　<span class="tag">原創</span>　·　<a href="src/juben180/078-ju.md">md</a><br>
<b>第 79 集</b>　<a href="gb079.html">资讯可信度</a>　<span class="tag">原創</span>　·　<a href="src/juben180/079-ju.md">md</a><br>
<b>第 80 集</b>　<a href="gb080.html">仓单博弈</a>　<span class="tag">原創</span>　·　<a href="src/juben180/080-ju.md">md</a><br>
<b>第 81 集</b>　<a href="gb081.html">再次施压</a>　<span class="tag">原創</span>　·　<a href="src/juben180/081-ju.md">md</a><br>
<b>第 82 集</b>　<a href="gb082.html">漂亮的陷阱</a>　<span class="tag">原創</span>　·　<a href="src/juben180/082-ju.md">md</a><br>
<b>第 83 集</b>　<a href="gb083.html">现货调研</a>　<span class="tag">原創</span>　·　<a href="src/juben180/083-ju.md">md</a><br>
<b>第 84 集</b>　<a href="gb084.html">宏观窗口</a>　<span class="tag">原創</span>　·　<a href="src/juben180/084-ju.md">md</a><br>
<b>第 85 集</b>　<a href="gb085.html">数据落地</a>　<span class="tag">原創</span>　·　<a href="src/juben180/085-ju.md">md</a><br>
<b>第 86 集</b>　<a href="gb086.html">后遗症</a>　<span class="tag">原創</span>　·　<a href="src/juben180/086-ju.md">md</a><br>
<b>第 87 集</b>　<a href="gb087.html">黃土的提醒</a>　·　<a href="src/juben180/087-ju.md">md</a><br>
<b>第 88 集</b>　<a href="gb088.html">资方分歧</a>　<span class="tag">原創</span>　·　<a href="src/juben180/088-ju.md">md</a><br>
<b>第 89 集</b>　<a href="gb089.html">守住规则</a>　<span class="tag">原創</span>　·　<a href="src/juben180/089-ju.md">md</a><br>
<b>第 90 集</b>　<a href="gb090.html">杠杆深渊</a>　<span class="tag">原創</span>　·　<a href="src/juben180/090-ju.md">md</a><br>
</p></details>
<details><summary>第四篇 國門死守・外資決戰　第 91–120 集（30 集）</summary>
<p class="dl">
<b>第 91 集</b>　<a href="gb091.html">围剿开始</a>　<span class="tag">原創</span>　·　<a href="src/juben180/091-ju.md">md</a><br>
<b>第 92 集</b>　<a href="gb092.html">国门防线</a>　<span class="tag">原創</span>　·　<a href="src/juben180/092-ju.md">md</a><br>
<b>第 93 集</b>　<a href="gb093.html">V3.0</a>　<span class="tag">原創</span>　·　<a href="src/juben180/093-ju.md">md</a><br>
<b>第 94 集</b>　<a href="gb094.html">毒丸</a>　<span class="tag">原創</span>　·　<a href="src/juben180/094-ju.md">md</a><br>
<b>第 95 集</b>　<a href="gb095.html">焦土</a>　<span class="tag">原創</span>　·　<a href="src/juben180/095-ju.md">md</a><br>
<b>第 96 集</b>　<a href="gb096.html">离岸的刀</a>　<span class="tag">原創</span>　·　<a href="src/juben180/096-ju.md">md</a><br>
<b>第 97 集</b>　<a href="gb097.html">内鬼的余波</a>　<span class="tag">原創</span>　·　<a href="src/juben180/097-ju.md">md</a><br>
<b>第 98 集</b>　<a href="gb098.html">舆论第二战</a>　<span class="tag">原創</span>　·　<a href="src/juben180/098-ju.md">md</a><br>
<b>第 99 集</b>　<a href="gb099.html">陳老太的葬禮</a>　·　<a href="src/juben180/099-ju.md">md</a><br>
<b>第 100 集</b>　<a href="gb100.html">山子的蜕变</a>　<span class="tag">原創</span>　·　<a href="src/juben180/100-ju.md">md</a><br>
<b>第 101 集</b>　<a href="gb101.html">小马的底线</a>　<span class="tag">原創</span>　·　<a href="src/juben180/101-ju.md">md</a><br>
<b>第 102 集</b>　<a href="gb102.html">包围网</a>　<span class="tag">原創</span>　·　<a href="src/juben180/102-ju.md">md</a><br>
<b>第 103 集</b>　<a href="gb103.html">铁律之夜</a>　<span class="tag">原創</span>　·　<a href="src/juben180/103-ju.md">md</a><br>
<b>第 104 集</b>　<a href="gb104.html">伤亡</a>　<span class="tag">原創</span>　·　<a href="src/juben180/104-ju.md">md</a><br>
<b>第 105 集</b>　<a href="gb105.html">返鄉</a>　·　<a href="src/juben180/105-ju.md">md</a><br>
<b>第 106 集</b>　<a href="gb106.html">第一轮结束</a>　<span class="tag">原創</span>　·　<a href="src/juben180/106-ju.md">md</a><br>
<b>第 107 集</b>　<a href="gb107.html">工具的边界</a>　<span class="tag">原創</span>　·　<a href="src/juben180/107-ju.md">md</a><br>
<b>第 108 集</b>　<a href="gb108.html">千金一诺</a>　·　<a href="src/juben180/108-ju.md">md</a><br>
<b>第 109 集</b>　<a href="gb109.html">离开的决定</a>　<span class="tag">原創</span>　·　<a href="src/juben180/109-ju.md">md</a><br>
<b>第 110 集</b>　<a href="gb110.html">交接</a>　<span class="tag">原創</span>　·　<a href="src/juben180/110-ju.md">md</a><br>
<b>第 111 集</b>　<a href="gb111.html">离岸</a>　<span class="tag">原創</span>　·　<a href="src/juben180/111-ju.md">md</a><br>
<b>第 112 集</b>　<a href="gb112.html">华尔街的第一眼</a>　<span class="tag">原創</span>　·　<a href="src/juben180/112-ju.md">md</a><br>
<b>第 113 集</b>　<a href="gb113.html">别人的规则</a>　<span class="tag">原創</span>　·　<a href="src/juben180/113-ju.md">md</a><br>
<b>第 114 集</b>　<a href="gb114.html">做空者的午餐会</a>　<span class="tag">原創</span>　·　<a href="src/juben180/114-ju.md">md</a><br>
<b>第 115 集</b>　<a href="gb115.html">美国的另一面</a>　<span class="tag">原創</span>　·　<a href="src/juben180/115-ju.md">md</a><br>
<b>第 116 集</b>　<a href="gb116.html">加密的入口</a>　<span class="tag">原創</span>　·　<a href="src/juben180/116-ju.md">md</a><br>
<b>第 117 集</b>　<a href="gb117.html">泡沫与饥民</a>　<span class="tag">原創</span>　·　<a href="src/juben180/117-ju.md">md</a><br>
<b>第 118 集</b>　<a href="gb118.html">DCOGAI 的种子</a>　<span class="tag">原創</span>　·　<a href="src/juben180/118-ju.md">md</a><br>
<b>第 119 集</b>　<a href="gb119.html">回國</a>　·　<a href="src/juben180/119-ju.md">md</a><br>
<b>第 120 集</b>　<a href="gb120.html">守门</a>　<span class="tag">原創</span>　·　<a href="src/juben180/120-ju.md">md</a><br>
</p></details>
<details><summary>第五篇 離岸遁世・全球封神　第 121–150 集（30 集）</summary>
<p class="dl">
<b>第 121 集</b>　<a href="gb121.html">重返华尔街</a>　<span class="tag">原創</span>　·　<a href="src/juben180/121-ju.md">md</a><br>
<b>第 122 集</b>　<a href="gb122.html">漂亮的回测</a>　<span class="tag">原創</span>　·　<a href="src/juben180/122-ju.md">md</a><br>
<b>第 123 集</b>　<a href="gb123.html">伪量化</a>　<span class="tag">原創</span>　·　<a href="src/juben180/123-ju.md">md</a><br>
<b>第 124 集</b>　<a href="gb124.html">信任的价格</a>　<span class="tag">原創</span>　·　<a href="src/juben180/124-ju.md">md</a><br>
<b>第 125 集</b>　<a href="gb125.html">做空者的逻辑</a>　<span class="tag">原創</span>　·　<a href="src/juben180/125-ju.md">md</a><br>
<b>第 126 集</b>　<a href="gb126.html">破产的城市</a>　<span class="tag">原創</span>　·　<a href="src/juben180/126-ju.md">md</a><br>
<b>第 127 集</b>　<a href="gb127.html">苏敏</a>　<span class="tag">原創</span>　·　<a href="src/juben180/127-ju.md">md</a><br>
<b>第 128 集</b>　<a href="gb128.html">伪市值管理</a>　<span class="tag">原創</span>　·　<a href="src/juben180/128-ju.md">md</a><br>
<b>第 129 集</b>　<a href="gb129.html">加密黑洞</a>　<span class="tag">原創</span>　·　<a href="src/juben180/129-ju.md">md</a><br>
<b>第 130 集</b>　<a href="gb130.html">插针</a>　<span class="tag">原創</span>　·　<a href="src/juben180/130-ju.md">md</a><br>
<b>第 131 集</b>　<a href="gb131.html">125 倍</a>　<span class="tag">原創</span>　·　<a href="src/juben180/131-ju.md">md</a><br>
<b>第 132 集</b>　<a href="gb132.html">归零</a>　<span class="tag">原創</span>　·　<a href="src/juben180/132-ju.md">md</a><br>
<b>第 133 集</b>　<a href="gb133.html">募资</a>　<span class="tag">原創</span>　·　<a href="src/juben180/133-ju.md">md</a><br>
<b>第 134 集</b>　<a href="gb134.html">被拒绝的资本</a>　<span class="tag">原創</span>　·　<a href="src/juben180/134-ju.md">md</a><br>
<b>第 135 集</b>　<a href="gb135.html">小周的来信</a>　<span class="tag">原創</span>　·　<a href="src/juben180/135-ju.md">md</a><br>
<b>第 136 集</b>　<a href="gb136.html">回不去的人</a>　<span class="tag">原創</span>　·　<a href="src/juben180/136-ju.md">md</a><br>
<b>第 137 集</b>　<a href="gb137.html">林知秋的夜</a>　<span class="tag">原創</span>　·　<a href="src/juben180/137-ju.md">md</a><br>
<b>第 138 集</b>　<a href="gb138.html">回鄉</a>　·　<a href="src/juben180/138-ju.md">md</a><br>
<b>第 139 集</b>　<a href="gb139.html">一碗麵，兩個蛋</a>　·　<a href="src/juben180/139-ju.md">md</a><br>
<b>第 140 集</b>　<a href="gb140.html">第一支团队</a>　<span class="tag">原創</span>　·　<a href="src/juben180/140-ju.md">md</a><br>
<b>第 141 集</b>　<a href="gb141.html">误报</a>　<span class="tag">原創</span>　·　<a href="src/juben180/141-ju.md">md</a><br>
<b>第 142 集</b>　<a href="gb142.html">苏敏的抉择</a>　<span class="tag">原創</span>　·　<a href="src/juben180/142-ju.md">md</a><br>
<b>第 143 集</b>　<a href="gb143.html">证据闭环</a>　<span class="tag">原創</span>　·　<a href="src/juben180/143-ju.md">md</a><br>
<b>第 144 集</b>　<a href="gb144.html">大 V 失声</a>　<span class="tag">原創</span>　·　<a href="src/juben180/144-ju.md">md</a><br>
<b>第 145 集</b>　<a href="gb145.html">苏敏的结局</a>　<span class="tag">原創</span>　·　<a href="src/juben180/145-ju.md">md</a><br>
<b>第 146 集</b>　<a href="gb146.html">DCOGAI V1.0</a>　<span class="tag">原創</span>　·　<a href="src/juben180/146-ju.md">md</a><br>
<b>第 147 集</b>　<a href="gb147.html">凯恩的新局</a>　<span class="tag">原創</span>　·　<a href="src/juben180/147-ju.md">md</a><br>
<b>第 148 集</b>　<a href="gb148.html">老江湖的话</a>　<span class="tag">原創</span>　·　<a href="src/juben180/148-ju.md">md</a><br>
<b>第 149 集</b>　<a href="gb149.html">出征前夜</a>　<span class="tag">原創</span>　·　<a href="src/juben180/149-ju.md">md</a><br>
<b>第 150 集</b>　<a href="gb150.html">壳</a>　<span class="tag">原創</span>　·　<a href="src/juben180/150-ju.md">md</a><br>
</p></details>
<details><summary>第六篇 幣海定鼎・DCOGAI 歸宗　第 151–180 集（30 集）</summary>
<p class="dl">
<b>第 151 集</b>　<a href="gb151.html">看不见的手</a>　<span class="tag">原創</span>　·　<a href="src/juben180/151-ju.md">md</a><br>
<b>第 152 集</b>　<a href="gb152.html">量化壳矩阵</a>　<span class="tag">原創</span>　·　<a href="src/juben180/152-ju.md">md</a><br>
<b>第 153 集</b>　<a href="gb153.html">订单切片</a>　<span class="tag">原創</span>　·　<a href="src/juben180/153-ju.md">md</a><br>
<b>第 154 集</b>　<a href="gb154.html">ETF 翘翘板</a>　<span class="tag">原創</span>　·　<a href="src/juben180/154-ju.md">md</a><br>
<b>第 155 集</b>　<a href="gb155.html">陈默</a>　<span class="tag">原創</span>　·　<a href="src/juben180/155-ju.md">md</a><br>
<b>第 156 集</b>　<a href="gb156.html">噪声伪装</a>　<span class="tag">原創</span>　·　<a href="src/juben180/156-ju.md">md</a><br>
<b>第 157 集</b>　<a href="gb157.html">期现耦合</a>　<span class="tag">原創</span>　·　<a href="src/juben180/157-ju.md">md</a><br>
<b>第 158 集</b>　<a href="gb158.html">金钱豹</a>　<span class="tag">原創</span>　·　<a href="src/juben180/158-ju.md">md</a><br>
<b>第 159 集</b>　<a href="gb159.html">云主机的痕迹</a>　<span class="tag">原創</span>　·　<a href="src/juben180/159-ju.md">md</a><br>
<b>第 160 集</b>　<a href="gb160.html">陈默的求证</a>　<span class="tag">原創</span>　·　<a href="src/juben180/160-ju.md">md</a><br>
<b>第 161 集</b>　<a href="gb161.html">报备的外壳</a>　<span class="tag">原創</span>　·　<a href="src/juben180/161-ju.md">md</a><br>
<b>第 162 集</b>　<a href="gb162.html">轮动收割</a>　<span class="tag">原創</span>　·　<a href="src/juben180/162-ju.md">md</a><br>
<b>第 163 集</b>　<a href="gb163.html">撤单闪电战</a>　<span class="tag">原創</span>　·　<a href="src/juben180/163-ju.md">md</a><br>
<b>第 164 集</b>　<a href="gb164.html">陈默的底线</a>　<span class="tag">原創</span>　·　<a href="src/juben180/164-ju.md">md</a><br>
<b>第 165 集</b>　<a href="gb165.html">源码里的秘密</a>　<span class="tag">原創</span>　·　<a href="src/juben180/165-ju.md">md</a><br>
<b>第 166 集</b>　<a href="gb166.html">收网</a>　<span class="tag">原創</span>　·　<a href="src/juben180/166-ju.md">md</a><br>
<b>第 167 集</b>　<a href="gb167.html">算法的供词</a>　<span class="tag">原創</span>　·　<a href="src/juben180/167-ju.md">md</a><br>
<b>第 168 集</b>　<a href="gb168.html">清算</a>　<span class="tag">原創</span>　·　<a href="src/juben180/168-ju.md">md</a><br>
<b>第 169 集</b>　<a href="gb169.html">归途</a>　<span class="tag">原創</span>　·　<a href="src/juben180/169-ju.md">md</a><br>
<b>第 170 集</b>　<a href="gb170.html">交易者的功课</a>　<span class="tag">原創</span>　·　<a href="src/juben180/170-ju.md">md</a><br>
<b>第 171 集</b>　<a href="gb171.html">新的代码</a>　<span class="tag">原創</span>　·　<a href="src/juben180/171-ju.md">md</a><br>
<b>第 172 集</b>　<a href="gb172.html">輸贏之外</a>　·　<a href="src/juben180/172-ju.md">md</a><br>
<b>第 173 集</b>　<a href="gb173.html">赛道幻象</a>　<span class="tag">原創</span>　·　<a href="src/juben180/173-ju.md">md</a><br>
<b>第 174 集</b>　<a href="gb174.html">盘眼的极限</a>　<span class="tag">原創</span>　·　<a href="src/juben180/174-ju.md">md</a><br>
<b>第 175 集</b>　<a href="gb175.html">证人的代价</a>　<span class="tag">原創</span>　·　<a href="src/juben180/175-ju.md">md</a><br>
<b>第 176 集</b>　<a href="gb176.html">模型不会心软</a>　<span class="tag">原創</span>　·　<a href="src/juben180/176-ju.md">md</a><br>
<b>第 177 集</b>　<a href="gb177.html">散户的铠甲</a>　<span class="tag">原創</span>　·　<a href="src/juben180/177-ju.md">md</a><br>
<b>第 178 集</b>　<a href="gb178.html">會見</a>　·　<a href="src/juben180/178-ju.md">md</a><br>
<b>第 179 集</b>　<a href="gb179.html">风起</a>　<span class="tag">原創</span>　·　<a href="src/juben180/179-ju.md">md</a><br>
<b>第 180 集</b>　<a href="gb180.html">定價</a>　·　<a href="src/juben180/180-ju.md">md</a><br>
</p></details>
<h2>人物定檔表 V1.0（鎖死版）</h2>
<p><b>每集寫之前先調用這張卡</b>：人物外形、性格、語言、關係、時間線不許漂移。
11 核心人物＋5 功能角色，每人一張定妝卡（形象鎖 / 聲音鎖 / 禁改），
附五項防漂移規則、首次登場集數鎖與每集頭部調用模板。</p>
<p class="dl"><a href="renshe.html">→ 進入人物定檔表</a>　·　<a href="src/renshe-shengjing.md">Markdown</a></p>

<h2>原著 × 劇本 對照清單</h2>
<p>以原著 130 回全文逐回檢索，找出三類差異：<b>原著有而劇本丟了</b>（阿婆救人線、助手早就在賣情報、跳樓者、二姐是半個母親、資本食言）、
<b>劇本新增</b>（凱恩、DCOGAI、加密市場、蘇敏、陳默）、<b>時間線錯位</b>（1992 千點攻防 → 2006 以後）。</p>
<p class="dl"><a href="duibiao.html">→ 進入對照清單</a>　·　<a href="src/duibiao.md">Markdown</a></p>

<h2>框架 V2 × 180 集</h2>
<p>把投資者決策訓練體系裡的 <b>22 個心理現象</b>逐一接到具體集數：哪一集承擔哪個現象、六幕如何對應六大篇、
以及「莊家戰術風險警示」與「量化參數」怎麼變成台詞。</p>
<p class="dl"><a href="kuangjia.html">→ 進入框架 V2 × 180 集對照</a></p>

<h2>读后感</h2>
<p>不是 K 线战法，也不是暴富神话。读完这本书，真正留下来的是一股敬畏：
<b>价值投资是道，趋势投机是术，二者不能颠倒</b>；工具与算法只放大认知，不赐予无敌。</p>
<p class="dl"><a href="duhougan-01.html">→ 读后感（一）股海无归途，归处有道义</a>　·　<a href="src/duhougan-01.md">Markdown</a></p>

<h2>180 集全劇骨架（先看這個）</h2>
<p>每集三行——<b>鉤子 / 核心 / 金句</b>。180 集全覆蓋，六大篇各 30 集不變。
附「全劇人物線一頁」與「三大紅線」，給編劇與製片人確認故事線用。完整分鏡待骨架確認後逐批擴寫。</p>
<p class="dl"><a href="gujia.html">→ 進入 180 集全劇骨架</a>　·　<a href="src/gujia-180.md">Markdown</a></p>

<h2>兩集已寫成逐鏡：第 178 集與第 180 集</h2>
<p>這兩集之間隔了兩集，但是同一句話的兩端——<b>第 178 集講「誰在買單」，第 180 集講「誰在定價」</b>。
兩集都是 18 鏡、180 秒，都是全劇最安靜的地方。</p>
<p class="dl">
<a href="ep178.html">→ 第 178 集〈會見〉</a>（全劇唯一純對話場；玻璃兩側，兩種資本哲學正面交鋒）　·　<a href="src/ep178-shotlist.md">Markdown</a><br>
<a href="ep180.html">→ 第 180 集〈定價〉</a>（終章；市場沒有淘汰誰，它只是換了一把尺子）　·　<a href="src/ep180-shotlist.md">Markdown</a>
</p>

<h2>六大篇結構</h2>
{act_table}

<h2>方法：先把節奏做出來，再花錢生成畫面</h2>
<p>每一集都走同一條流水線，順序不能顛倒：</p>
<ol>
<li><b>分段</b>——把 180 秒切成 12 個敘事單元（快慢有別，不是平均切）。</li>
<li><b>逐鏡</b>——每單元 1–3 個機位，全片約 40 個鏡頭，單鏡不超過 6 秒（超過 AI 會漂移變形）。</li>
<li><b>定妝</b>——角色先出四視定妝圖，之後所有鏡頭用圖生視頻，固定 seed，同一張臉。</li>
<li><b>合成</b>——AI 只生成畫面；所有文字、數字、K 線刻度、UI、字幕，全部後期合成。</li>
<li><b>驗收</b>——每集 12 條硬指標，過不了就重做，不修。</li>
</ol>

<h2>金句 → 台詞</h2>
<p>原著 136 回問答裡抽出 679 條原文金句，逐條標明「誰來說」：反用（交給反派）、判詞（作者視角字幕卡）、證詞（交給被收割的人）。
另附 12 條人物判詞、六篇讖語與 12 組場景對照。</p>
<p class="dl"><a href="jinju.html">→ 進入金句庫與用法對照</a></p>

<h2>180 集完整劇本</h2>
<p>全 180 集正文已同步上線，按六大篇分篇編目，單集一頁，附「本集落點」。
每集固定四段：鉤子（0–3s）／中段敘事（4–170s）／收尾懸念（170–180s）／本集落點。</p>
<p class="dl"><a href="juben/index.html">→ 進入 180 集劇本目錄</a>　·　<a href="src/juben-180.md">全集 Markdown 下載</a></p>

<h2>素材下載</h2>
<p class="dl">
<a href="src/ep01-shotlist.md">第 1 集逐鏡腳本（Markdown，22 KB）</a>　·　
<a href="src/ep01-storyboard.md">第 1 集分段分鏡（Markdown，18 KB）</a>　·　
</p>

<h2>為什麼不做「一句話生成 15 秒」</h2>
<ul>
<li><b>文字會爛掉。</b>生成模型畫出來的字是形狀不是字——盤口、金額、K 線刻度全部不可讀。所以文字必須後期疊。</li>
<li><b>臉會變。</b>180 集要同一張臉；每鏡重捏一次，2700 個鏡頭就是 2700 張不同的臉。</li>
<li><b>節奏會失控。</b>15 秒切 25 刀是把「鉤子」拉滿全片；180 秒要的是快慢有別，前面三秒狠，中間敢慢 40 秒。</li>
</ul>
<p>這三件事決定了 pipeline，而不是決定了畫質。</p>
</article>"""
    return page("《股路不歸》短劇改編 · 分鏡與逐鏡腳本", "《股路不歸》180 集豎屏短劇改編：六大篇結構、第 1 集 40 鏡逐鏡腳本、生成提示詞與驗收指標。", "index.html", body, "短劇改編")


def build_ep001() -> str:
    md = (SRC / "ep01-shotlist.md").read_text(encoding="utf-8")
    body_md = md_to_html(md)
    body = f"""<article>
<p class="dl"><a href="index.html">← 回短劇改編</a>　·　<a href="src/ep01-shotlist.md" download>下載 Markdown 原檔</a></p>
{body_md}
</article>"""
    return page("第 1 集〈刀已入手〉逐鏡拍攝腳本 · 《股路不歸》短劇改編",
                "第 1 集 40 鏡逐鏡腳本：時間碼、景別、運鏡、台詞、生成提示詞、後期合成層與 12 條驗收指標。",
                "ep001.html", body, "短劇改編")


MD_PAGES = [
    ("liangpian-fangan.md", "liangpian.html",
     "兩條 15 秒樣片的完善方案 · 《股路不歸》短劇改編",
     "读後感片與成本片的實測診斷與重製腳本：片長、刀數、亮度、字幕、交付規格，含逐段時間碼。"),
    ("juben/001-ju.md", "ju001.html",
     "第 1 集〈夢繞股海冬夜長〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 1 回改編的 3 分鐘對白劇本：11 場、畫外音＋對白、逐字標註原文依據、附取捨說明。"),
    ("juben/002-ju.md", "ju002.html",
     "第 2 集〈股海滄桑見浮沉〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 2 回改編：散戶恐慌、老太太暈倒無人過問、他找人說話反而更糟、對著玻璃說「我可能會笑吧」。"),
    ("juben/003-ju.md", "ju003.html",
     "第 3 集〈衡山夜半叉頭聲〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 3 回改編：凌晨兩點的衡山路、聽不懂的上海話、對前台女孩的刻薄、電梯鏡中一笑。全劇唯一不碰市場的一集。"),
    ("juben/004-ju.md", "ju004.html",
     "第 4 集〈股海冬深憶故牛〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 4 回改編：堵住領導、下「全部砸進去」的指令、1800 元的皮鞋與一頭牛、父親的牛摔死後「心裡偷偷地樂」。"),
    ("juben/006-ju.md", "ju006.html",
     "第 6 集〈峰巔收韁身自輕〉對白劇本 · 《股路不歸》短劇改編",
     "第一次「全部出貨」：6 倍利潤；罵助手「蠢豬」；用結婚頂領導；收在他走向散戶大廳的習慣。"),
    ("juben/007-ju.md", "ju007.html",
     "第 7 集〈除夕股海話歸程〉對白劇本 · 《股路不歸》短劇改編",
     "全劇唯一一次救人成功：給阿婆一個價位、一個日期；「牛可以吹，這險不能冒」；收在年三十的街頭。"),
    ("juben/008-ju.md", "ju008.html",
     "第 8 集〈雪夜歸鄉思股海〉對白劇本 · 《股路不歸》短劇改編",
     "養父身世揭開；雪、煮肉湯、篝火繞圈、2 毛錢壓歲錢；「西方統計學只是工具，靈魂是哲學」。"),
    ("juben/009-ju.md", "ju009.html",
     "第 9 集〈父子爐前憶股潮〉對白劇本 · 《股路不歸》短劇改編",
     "他給父親擀麵；460 點、三大救市、600 點野馬；「你必須作出還要漲 1000 點的架勢」；收在兩碗麵。"),
    ("juben/013-ju.md", "ju013.html",
     "第 13 集〈跳空驚瀾獨醒時〉對白劇本 · 《股路不歸》短劇改編",
     "咖啡館裡的爭論：他成局外人；「我們就是操縱市場價格的人」；報紙傳言；第四個跳空缺口；足球裁判的比喻。"),
    ("juben/014-ju.md", "ju014.html",
     "第 14 集〈股海虛火 K 線涼〉對白劇本 · 《股路不歸》短劇改編",
     "缺口、上影線、縮量；買進櫃檯人擠人、賣出櫃檯沒人；K 線來自日本米市；「中國古代哲學」。"),
    ("juben/011-ju.md", "ju011.html",
     "第 11 集〈村口別父赴股海〉對白劇本 · 《股路不歸》短劇改編",
     "全劇情感最重的一集：挑水、喜鵲、姐姐的燒餅、父親送他到村口哭；收在「天天在村口看」。"),
    ("juben/012-ju.md", "ju012.html",
     "第 12 集〈萬人搶籌我獨清〉對白劇本 · 《股路不歸》短劇改編",
     "全劇第一次智力高潮：一上午找不到依據、承認「我是不是錯了」、新開戶增40%、BRAR高於AR 2.5倍、「三天全部出完」。"),
    ("juben/010-ju.md", "ju010.html",
     "第 10 集〈煤油燈下話滄桑〉對白劇本 · 《股路不歸》短劇改編",
     "他向父親解釋怎麼坐莊；父親問「這不是騙人嗎」；美金被當假錢；他唯一一次哭，且立刻轉身。"),
    ("juben/005-ju.md", "ju005.html",
     "第 5 集〈心戰股海憶父恩〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 5 回改編：虧損 40% 死扛、「看誰先崩潰」、父親背他走幾十里山路、那扇畫著麵條的玻璃窗。"),
    ("renshe-dingdang.md", "renshe.html",
     "人物定檔表 V1.0（鎖死版）· 《股路不歸》短劇改編",
     "11 核心人物＋5 功能角色的定妝卡：形象鎖、聲音鎖、禁改；五項防漂移規則與首次登場集數鎖。每集寫前先調用。"),
    ("duibiao.md", "duibiao.html",
     "原著 130 回 × 180 集骨架 對照清單 · 短劇改編",
     "找出原著有而劇本丟了什麼、劇本加了什麼原著沒有的、哪些地方時間線錯位：阿婆救人線、助手早賣情報、跳樓者、二姐半個母親、資本食言。"),
    ("gujia-180.md", "gujia.html",
     "《股路不歸》180 集全劇骨架 · 短劇改編",
     "180 集「鉤子 / 核心 / 金句」三行骨架，附全劇人物線一頁與三大紅線。給編劇與製片人看的故事線。"),
    ("ep180-shotlist.md", "ep180.html",
     "第 180 集〈定價〉終章逐鏡腳本 · 《股路不歸》短劇改編",
     "全劇最終集：18 鏡、180 秒。市場沒有淘汰誰，它只是換了一把尺子。"),
    ("ep178-shotlist.md", "ep178.html",
     "第 178 集〈會見〉逐鏡腳本 · 《股路不歸》短劇改編",
     "第六篇倒數第三集：全劇唯一純對話場。18 鏡、180 秒，兩種資本哲學在玻璃兩側正面交鋒。"),
    ("juben/015-ju.md", "ju015.html",
     "第 15 集〈回光返照梦难眠〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 15 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/016-ju.md", "ju016.html",
     "第 16 集〈密谋托市夜深沉〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 16 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/017-ju.md", "ju017.html",
     "第 17 集〈夜设奇局梦白发〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 17 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/018-ju.md", "ju018.html",
     "第 18 集〈杀手整装布陷阱〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 18 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/019-ju.md", "ju019.html",
     "第 19 集〈暗涌浙资夜梦惊〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 19 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/020-ju.md", "ju020.html",
     "第 20 集〈破千五布连环计〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 20 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/021-ju.md", "ju021.html",
     "第 21 集〈断珠惊魂沪上夜〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 21 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/022-ju.md", "ju022.html",
     "第 22 集〈灯红酒绿夜筹谋〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 22 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/023-ju.md", "ju023.html",
     "第 23 集〈晨筹低吸午砸盘〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 23 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/024-ju.md", "ju024.html",
     "第 24 集〈驚魂周五急出倉〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 24 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/025-ju.md", "ju025.html",
     "第 25 集〈黃昏出盡滿倉愁〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 25 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/026-ju.md", "ju026.html",
     "第 26 集〈酒酣论股测人心〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 26 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/027-ju.md", "ju027.html",
     "第 27 集〈酒吧夜話全民兵〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 27 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/028-ju.md", "ju028.html",
     "第 28 集〈苦咖座中听涨声〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 28 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/029-ju.md", "ju029.html",
     "第 29 集〈钟鸣惊梦停报单〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 29 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/030-ju.md", "ju030.html",
     "第 30 集〈哀乐忆父股海愁〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 30 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/031-ju.md", "ju031.html",
     "第 31 集〈夜听人言谋退路〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 31 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/032-ju.md", "ju032.html",
     "第 32 集〈冬晨股海起波澜〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 32 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/033-ju.md", "ju033.html",
     "第 33 集〈笑看資潮逐浪高〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 33 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/034-ju.md", "ju034.html",
     "第 34 集〈春野爭田悟股場〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 34 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/035-ju.md", "ju035.html",
     "第 35 集〈卅点低开梦碎时〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 35 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/036-ju.md", "ju036.html",
     "第 36 集〈股海翻云出货忙〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 36 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/037-ju.md", "ju037.html",
     "第 37 集〈独倚阳台望寒星〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 37 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/038-ju.md", "ju038.html",
     "第 38 集〈狼来三唤人犹醉〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 38 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/039-ju.md", "ju039.html",
     "第 39 集〈诱多砸盘路不归〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 39 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/040-ju.md", "ju040.html",
     "第 40 集〈跌市拉红戏众生〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 40 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/041-ju.md", "ju041.html",
     "第 41 集〈三震急抛哀乐眠〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 41 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/042-ju.md", "ju042.html",
     "第 42 集〈红盘如饵钓浮沉〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 42 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/043-ju.md", "ju043.html",
     "第 43 集〈哀乐低回股海长〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 43 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/044-ju.md", "ju044.html",
     "第 44 集〈砸破千二誘眾生〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 44 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/045-ju.md", "ju045.html",
     "第 45 集〈千点疯涨血雨腥〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 45 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/046-ju.md", "ju046.html",
     "第 46 集〈血雨腥风葬股魂〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 46 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/047-ju.md", "ju047.html",
     "第 47 集〈哀曲繞梁夜謀深〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 47 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/048-ju.md", "ju048.html",
     "第 48 集〈静安寺前股海潮〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 48 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/049-ju.md", "ju049.html",
     "第 49 集〈破千四陽線如刀〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 49 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/050-ju.md", "ju050.html",
     "第 50 集〈晴日高开暗出货〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 50 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/051-ju.md", "ju051.html",
     "第 51 集〈哀乐声中别股海〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 51 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/052-ju.md", "ju052.html",
     "第 52 集〈海畔觀潮識盈虛〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 52 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/053-ju.md", "ju053.html",
     "第 53 集〈卸甲收官看众生〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 53 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/054-ju.md", "ju054.html",
     "第 54 集〈口脂书血记归期〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 54 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/055-ju.md", "ju055.html",
     "第 55 集〈独饮还乡步夜山〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 55 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/056-ju.md", "ju056.html",
     "第 56 集〈山道夜話憶童年〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 56 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/057-ju.md", "ju057.html",
     "第 57 集〈别却青苗入市寒〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 57 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/058-ju.md", "ju058.html",
     "第 58 集〈山村歸途念姐恩〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 58 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/059-ju.md", "ju059.html",
     "第 59 集〈村口望断慈父影〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 59 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/060-ju.md", "ju060.html",
     "第 60 集〈黄浦江畔夜布局〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 60 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/061-ju.md", "ju061.html",
     "第 61 集〈暗燈哀樂布虛實〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 61 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/062-ju.md", "ju062.html",
     "第 62 集〈股海翻雲夜獨行〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 62 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/063-ju.md", "ju063.html",
     "第 63 集〈月临黄浦夜藏锋〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 63 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/064-ju.md", "ju064.html",
     "第 64 集〈谣风催涨暗抛筹〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 64 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/065-ju.md", "ju065.html",
     "第 65 集〈哀乐涤心探虚实〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 65 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/066-ju.md", "ju066.html",
     "第 66 集〈股海沉浮一碗麵〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 66 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/067-ju.md", "ju067.html",
     "第 67 集〈夜宴谋成独怅然〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 67 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/068-ju.md", "ju068.html",
     "第 68 集〈冲高回落山洪近〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 68 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/069-ju.md", "ju069.html",
     "第 69 集〈股海孤眠听妄言〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 69 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/070-ju.md", "ju070.html",
     "第 70 集〈酒醒麻局悟股机〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 70 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/071-ju.md", "ju071.html",
     "第 71 集〈鹤颈折时千点寒〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 71 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/072-ju.md", "ju072.html",
     "第 72 集〈申江夜筹护千点〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 72 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/073-ju.md", "ju073.html",
     "第 73 集〈寒夜谋破千点关〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 73 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/074-ju.md", "ju074.html",
     "第 74 集〈千点失守老妪惊〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 74 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/075-ju.md", "ju075.html",
     "第 75 集〈静安寺前泪染襟〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 75 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/076-ju.md", "ju076.html",
     "第 76 集〈哀乐声中谋千点〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 76 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/077-ju.md", "ju077.html",
     "第 77 集〈双阴如碑血未干〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 77 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/078-ju.md", "ju078.html",
     "第 78 集〈谣传救市股海惊〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 78 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/079-ju.md", "ju079.html",
     "第 79 集〈洗盘建仓雨转晴〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 79 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/080-ju.md", "ju080.html",
     "第 80 集〈夜雨江湖谋冷暖〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 80 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/081-ju.md", "ju081.html",
     "第 81 集〈股评喧嚣人独醒〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 81 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/082-ju.md", "ju082.html",
     "第 82 集〈自拉自唱建仓难〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 82 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/083-ju.md", "ju083.html",
     "第 83 集〈温水煮蛙破僵局〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 83 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/084-ju.md", "ju084.html",
     "第 84 集〈静水藏锋守盘局〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 84 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/085-ju.md", "ju085.html",
     "第 85 集〈万骨功成独怅然〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 85 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/086-ju.md", "ju086.html",
     "第 86 集〈弄堂独行闻雪崩〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 86 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/087-ju.md", "ju087.html",
     "第 87 集〈地量收阳蓄深机〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 87 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/088-ju.md", "ju088.html",
     "第 88 集〈拉抬打压测浮沉〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 88 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/089-ju.md", "ju089.html",
     "第 89 集〈孤影临江谋决战〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 89 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/090-ju.md", "ju090.html",
     "第 90 集〈第九十一回〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 90 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/091-ju.md", "ju091.html",
     "第 91 集〈醉醒思亲对股潮〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 91 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/092-ju.md", "ju092.html",
     "第 92 集〈蛇夢縈心股海狂〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 92 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/093-ju.md", "ju093.html",
     "第 93 集〈人氣如潮人將散〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 93 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/094-ju.md", "ju094.html",
     "第 94 集〈砸盘洗筹隐忧长〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 94 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/095-ju.md", "ju095.html",
     "第 95 集〈惊涛股海孤舟撑〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 95 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/096-ju.md", "ju096.html",
     "第 96 集〈衡山夜酌定沉浮〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 96 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/097-ju.md", "ju097.html",
     "第 97 集〈独斟哀乐夜未央〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 97 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/098-ju.md", "ju098.html",
     "第 98 集〈满城喊涨我独抛〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 98 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/099-ju.md", "ju099.html",
     "第 99 集〈情义冲天收长阳〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 99 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/100-ju.md", "ju100.html",
     "第 100 集〈冷雨操盘杀机藏〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 100 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/101-ju.md", "ju101.html",
     "第 101 集〈翻云覆雨股海惊〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 101 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/102-ju.md", "ju102.html",
     "第 102 集〈股海危局谋砥柱〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 102 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/103-ju.md", "ju103.html",
     "第 103 集〈豪饮释嫌谋退兵〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 103 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/104-ju.md", "ju104.html",
     "第 104 集〈千金一诺转头空〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 104 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/105-ju.md", "ju105.html",
     "第 105 集〈蓝筹初兴股海波〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 105 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/106-ju.md", "ju106.html",
     "第 106 集〈雪崩驚魂鎖局深〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 106 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/107-ju.md", "ju107.html",
     "第 107 集〈噩梦惊魂筹大计〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 107 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/108-ju.md", "ju108.html",
     "第 108 集〈红房夜宴谋推涨〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 108 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/109-ju.md", "ju109.html",
     "第 109 集〈夜阑把盏话浮沉〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 109 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/110-ju.md", "ju110.html",
     "第 110 集〈股海屠牛夜话长〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 110 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/111-ju.md", "ju111.html",
     "第 111 集〈十字星照人间路〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 111 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/112-ju.md", "ju112.html",
     "第 112 集〈夜读红楼悟机心〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 112 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/113-ju.md", "ju113.html",
     "第 113 集〈浴读红楼悟杀机〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 113 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/114-ju.md", "ju114.html",
     "第 114 集〈砸盘惊魂洗浮筹〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 114 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/115-ju.md", "ju115.html",
     "第 115 集〈夜宿水乡听蛙声〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 115 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/116-ju.md", "ju116.html",
     "第 116 集〈水乡鼓乐涤尘心〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 116 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/117-ju.md", "ju117.html",
     "第 117 集〈阴线高悬引狂潮〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 117 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/118-ju.md", "ju118.html",
     "第 118 集〈高台沽货笑泪间〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 118 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/119-ju.md", "ju119.html",
     "第 119 集〈阴线蓄势夜筹谋〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 119 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/120-ju.md", "ju120.html",
     "第 120 集〈雨中哀乐倒仓时〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 120 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/121-ju.md", "ju121.html",
     "第 121 集〈股海陰雲夢飛山〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 121 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/122-ju.md", "ju122.html",
     "第 122 集〈晴空股海千层浪〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 122 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/123-ju.md", "ju123.html",
     "第 123 集〈股海狂潮夜运筹〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 123 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/124-ju.md", "ju124.html",
     "第 124 集〈晴日股海暗潮生〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 124 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/125-ju.md", "ju125.html",
     "第 125 集〈夜释私仇心自宽〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 125 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/126-ju.md", "ju126.html",
     "第 126 集〈古镇月明别宴长〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 126 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/127-ju.md", "ju127.html",
     "第 127 集〈哀乐声中收巨阳〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 127 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/128-ju.md", "ju128.html",
     "第 128 集〈一夕狂澜万家泪〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 128 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/129-ju.md", "ju129.html",
     "第 129 集〈股海雪崩钟摆停〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 129 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("juben/130-ju.md", "ju130.html",
     "第 130 集〈泪别沪上熊途遥〉對白劇本 · 《股路不歸》短劇改編",
     "依原著第 130 回改編的 3 分鐘對白劇本，逐字標註原文依據。"),
    ("duhougan-01.md", "duhougan-01.html",
     "《股路不归》读后感（一）｜股海无归途，归处有道义 · DCOGAI 研发团队",
     "原著读后：坐庄的底层逻辑、道与术的次序、王红军这个人物身上的道义底色。"),
    ("juben180/001-ju.md", "gb001.html",
     "第 1 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 1 集：场次、对白、景别、原文依据。"),
    ("juben180/002-ju.md", "gb002.html",
     "第 2 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 2 集：场次、对白、景别、原文依据。"),
    ("juben180/003-ju.md", "gb003.html",
     "第 3 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 3 集：场次、对白、景别、原文依据。"),
    ("juben180/004-ju.md", "gb004.html",
     "第 4 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 4 集：场次、对白、景别、原文依据。"),
    ("juben180/005-ju.md", "gb005.html",
     "第 5 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 5 集：场次、对白、景别、原文依据。"),
    ("juben180/006-ju.md", "gb006.html",
     "第 6 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 6 集：场次、对白、景别、原文依据。"),
    ("juben180/007-ju.md", "gb007.html",
     "第 7 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 7 集：场次、对白、景别、原文依据。"),
    ("juben180/008-ju.md", "gb008.html",
     "第 8 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 8 集：场次、对白、景别、原文依据。"),
    ("juben180/009-ju.md", "gb009.html",
     "第 9 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 9 集：场次、对白、景别、原文依据。"),
    ("juben180/010-ju.md", "gb010.html",
     "第 10 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 10 集：场次、对白、景别、原文依据。"),
    ("juben180/011-ju.md", "gb011.html",
     "第 11 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 11 集：场次、对白、景别、原文依据。"),
    ("juben180/012-ju.md", "gb012.html",
     "第 12 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 12 集：场次、对白、景别、原文依据。"),
    ("juben180/013-ju.md", "gb013.html",
     "第 13 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 13 集：场次、对白、景别、原文依据。"),
    ("juben180/014-ju.md", "gb014.html",
     "第 14 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 14 集：场次、对白、景别、原文依据。"),
    ("juben180/015-ju.md", "gb015.html",
     "第 15 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 15 集：场次、对白、景别、原文依据。"),
    ("juben180/016-ju.md", "gb016.html",
     "第 16 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 16 集：场次、对白、景别、原文依据。"),
    ("juben180/017-ju.md", "gb017.html",
     "第 17 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 17 集：场次、对白、景别、原文依据。"),
    ("juben180/018-ju.md", "gb018.html",
     "第 18 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 18 集：场次、对白、景别、原文依据。"),
    ("juben180/019-ju.md", "gb019.html",
     "第 19 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 19 集：场次、对白、景别、原文依据。"),
    ("juben180/020-ju.md", "gb020.html",
     "第 20 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 20 集：场次、对白、景别、原文依据。"),
    ("juben180/021-ju.md", "gb021.html",
     "第 21 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 21 集：场次、对白、景别、原文依据。"),
    ("juben180/022-ju.md", "gb022.html",
     "第 22 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 22 集：场次、对白、景别、原文依据。"),
    ("juben180/023-ju.md", "gb023.html",
     "第 23 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 23 集：场次、对白、景别、原文依据。"),
    ("juben180/024-ju.md", "gb024.html",
     "第 24 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 24 集：场次、对白、景别、原文依据。"),
    ("juben180/025-ju.md", "gb025.html",
     "第 25 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 25 集：场次、对白、景别、原文依据。"),
    ("juben180/026-ju.md", "gb026.html",
     "第 26 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 26 集：场次、对白、景别、原文依据。"),
    ("juben180/027-ju.md", "gb027.html",
     "第 27 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 27 集：场次、对白、景别、原文依据。"),
    ("juben180/028-ju.md", "gb028.html",
     "第 28 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 28 集：场次、对白、景别、原文依据。"),
    ("juben180/029-ju.md", "gb029.html",
     "第 29 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 29 集：场次、对白、景别、原文依据。"),
    ("juben180/030-ju.md", "gb030.html",
     "第 30 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 30 集：场次、对白、景别、原文依据。"),
    ("juben180/031-ju.md", "gb031.html",
     "第 31 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 31 集：场次、对白、景别、原文依据。"),
    ("juben180/032-ju.md", "gb032.html",
     "第 32 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 32 集：场次、对白、景别、原文依据。"),
    ("juben180/033-ju.md", "gb033.html",
     "第 33 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 33 集：场次、对白、景别、原文依据。"),
    ("juben180/034-ju.md", "gb034.html",
     "第 34 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 34 集：场次、对白、景别、原文依据。"),
    ("juben180/035-ju.md", "gb035.html",
     "第 35 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 35 集：场次、对白、景别、原文依据。"),
    ("juben180/036-ju.md", "gb036.html",
     "第 36 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 36 集：场次、对白、景别、原文依据。"),
    ("juben180/037-ju.md", "gb037.html",
     "第 37 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 37 集：场次、对白、景别、原文依据。"),
    ("juben180/038-ju.md", "gb038.html",
     "第 38 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 38 集：场次、对白、景别、原文依据。"),
    ("juben180/039-ju.md", "gb039.html",
     "第 39 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 39 集：场次、对白、景别、原文依据。"),
    ("juben180/040-ju.md", "gb040.html",
     "第 40 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 40 集：场次、对白、景别、原文依据。"),
    ("juben180/041-ju.md", "gb041.html",
     "第 41 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 41 集：场次、对白、景别、原文依据。"),
    ("juben180/042-ju.md", "gb042.html",
     "第 42 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 42 集：场次、对白、景别、原文依据。"),
    ("juben180/043-ju.md", "gb043.html",
     "第 43 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 43 集：场次、对白、景别、原文依据。"),
    ("juben180/044-ju.md", "gb044.html",
     "第 44 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 44 集：场次、对白、景别、原文依据。"),
    ("juben180/045-ju.md", "gb045.html",
     "第 45 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 45 集：场次、对白、景别、原文依据。"),
    ("juben180/046-ju.md", "gb046.html",
     "第 46 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 46 集：场次、对白、景别、原文依据。"),
    ("juben180/047-ju.md", "gb047.html",
     "第 47 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 47 集：场次、对白、景别、原文依据。"),
    ("juben180/048-ju.md", "gb048.html",
     "第 48 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 48 集：场次、对白、景别、原文依据。"),
    ("juben180/049-ju.md", "gb049.html",
     "第 49 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 49 集：场次、对白、景别、原文依据。"),
    ("juben180/050-ju.md", "gb050.html",
     "第 50 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 50 集：场次、对白、景别、原文依据。"),
    ("juben180/051-ju.md", "gb051.html",
     "第 51 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 51 集：场次、对白、景别、原文依据。"),
    ("juben180/052-ju.md", "gb052.html",
     "第 52 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 52 集：场次、对白、景别、原文依据。"),
    ("juben180/053-ju.md", "gb053.html",
     "第 53 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 53 集：场次、对白、景别、原文依据。"),
    ("juben180/054-ju.md", "gb054.html",
     "第 54 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 54 集：场次、对白、景别、原文依据。"),
    ("juben180/055-ju.md", "gb055.html",
     "第 55 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 55 集：场次、对白、景别、原文依据。"),
    ("juben180/056-ju.md", "gb056.html",
     "第 56 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 56 集：场次、对白、景别、原文依据。"),
    ("juben180/057-ju.md", "gb057.html",
     "第 57 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 57 集：场次、对白、景别、原文依据。"),
    ("juben180/058-ju.md", "gb058.html",
     "第 58 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 58 集：场次、对白、景别、原文依据。"),
    ("juben180/059-ju.md", "gb059.html",
     "第 59 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 59 集：场次、对白、景别、原文依据。"),
    ("juben180/060-ju.md", "gb060.html",
     "第 60 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 60 集：场次、对白、景别、原文依据。"),
    ("juben180/061-ju.md", "gb061.html",
     "第 61 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 61 集：场次、对白、景别、原文依据。"),
    ("juben180/062-ju.md", "gb062.html",
     "第 62 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 62 集：场次、对白、景别、原文依据。"),
    ("juben180/063-ju.md", "gb063.html",
     "第 63 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 63 集：场次、对白、景别、原文依据。"),
    ("juben180/064-ju.md", "gb064.html",
     "第 64 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 64 集：场次、对白、景别、原文依据。"),
    ("juben180/065-ju.md", "gb065.html",
     "第 65 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 65 集：场次、对白、景别、原文依据。"),
    ("juben180/066-ju.md", "gb066.html",
     "第 66 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 66 集：场次、对白、景别、原文依据。"),
    ("juben180/067-ju.md", "gb067.html",
     "第 67 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 67 集：场次、对白、景别、原文依据。"),
    ("juben180/068-ju.md", "gb068.html",
     "第 68 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 68 集：场次、对白、景别、原文依据。"),
    ("juben180/069-ju.md", "gb069.html",
     "第 69 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 69 集：场次、对白、景别、原文依据。"),
    ("juben180/070-ju.md", "gb070.html",
     "第 70 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 70 集：场次、对白、景别、原文依据。"),
    ("juben180/071-ju.md", "gb071.html",
     "第 71 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 71 集：场次、对白、景别、原文依据。"),
    ("juben180/072-ju.md", "gb072.html",
     "第 72 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 72 集：场次、对白、景别、原文依据。"),
    ("juben180/073-ju.md", "gb073.html",
     "第 73 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 73 集：场次、对白、景别、原文依据。"),
    ("juben180/074-ju.md", "gb074.html",
     "第 74 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 74 集：场次、对白、景别、原文依据。"),
    ("juben180/075-ju.md", "gb075.html",
     "第 75 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 75 集：场次、对白、景别、原文依据。"),
    ("juben180/076-ju.md", "gb076.html",
     "第 76 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 76 集：场次、对白、景别、原文依据。"),
    ("juben180/077-ju.md", "gb077.html",
     "第 77 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 77 集：场次、对白、景别、原文依据。"),
    ("juben180/078-ju.md", "gb078.html",
     "第 78 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 78 集：场次、对白、景别、原文依据。"),
    ("juben180/079-ju.md", "gb079.html",
     "第 79 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 79 集：场次、对白、景别、原文依据。"),
    ("juben180/080-ju.md", "gb080.html",
     "第 80 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 80 集：场次、对白、景别、原文依据。"),
    ("juben180/081-ju.md", "gb081.html",
     "第 81 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 81 集：场次、对白、景别、原文依据。"),
    ("juben180/082-ju.md", "gb082.html",
     "第 82 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 82 集：场次、对白、景别、原文依据。"),
    ("juben180/083-ju.md", "gb083.html",
     "第 83 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 83 集：场次、对白、景别、原文依据。"),
    ("juben180/084-ju.md", "gb084.html",
     "第 84 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 84 集：场次、对白、景别、原文依据。"),
    ("juben180/085-ju.md", "gb085.html",
     "第 85 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 85 集：场次、对白、景别、原文依据。"),
    ("juben180/086-ju.md", "gb086.html",
     "第 86 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 86 集：场次、对白、景别、原文依据。"),
    ("juben180/087-ju.md", "gb087.html",
     "第 87 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 87 集：场次、对白、景别、原文依据。"),
    ("juben180/088-ju.md", "gb088.html",
     "第 88 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 88 集：场次、对白、景别、原文依据。"),
    ("juben180/089-ju.md", "gb089.html",
     "第 89 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 89 集：场次、对白、景别、原文依据。"),
    ("juben180/090-ju.md", "gb090.html",
     "第 90 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 90 集：场次、对白、景别、原文依据。"),
    ("juben180/091-ju.md", "gb091.html",
     "第 91 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 91 集：场次、对白、景别、原文依据。"),
    ("juben180/092-ju.md", "gb092.html",
     "第 92 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 92 集：场次、对白、景别、原文依据。"),
    ("juben180/093-ju.md", "gb093.html",
     "第 93 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 93 集：场次、对白、景别、原文依据。"),
    ("juben180/094-ju.md", "gb094.html",
     "第 94 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 94 集：场次、对白、景别、原文依据。"),
    ("juben180/095-ju.md", "gb095.html",
     "第 95 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 95 集：场次、对白、景别、原文依据。"),
    ("juben180/096-ju.md", "gb096.html",
     "第 96 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 96 集：场次、对白、景别、原文依据。"),
    ("juben180/097-ju.md", "gb097.html",
     "第 97 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 97 集：场次、对白、景别、原文依据。"),
    ("juben180/098-ju.md", "gb098.html",
     "第 98 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 98 集：场次、对白、景别、原文依据。"),
    ("juben180/099-ju.md", "gb099.html",
     "第 99 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 99 集：场次、对白、景别、原文依据。"),
    ("juben180/100-ju.md", "gb100.html",
     "第 100 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 100 集：场次、对白、景别、原文依据。"),
    ("juben180/101-ju.md", "gb101.html",
     "第 101 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 101 集：场次、对白、景别、原文依据。"),
    ("juben180/102-ju.md", "gb102.html",
     "第 102 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 102 集：场次、对白、景别、原文依据。"),
    ("juben180/103-ju.md", "gb103.html",
     "第 103 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 103 集：场次、对白、景别、原文依据。"),
    ("juben180/104-ju.md", "gb104.html",
     "第 104 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 104 集：场次、对白、景别、原文依据。"),
    ("juben180/105-ju.md", "gb105.html",
     "第 105 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 105 集：场次、对白、景别、原文依据。"),
    ("juben180/106-ju.md", "gb106.html",
     "第 106 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 106 集：场次、对白、景别、原文依据。"),
    ("juben180/107-ju.md", "gb107.html",
     "第 107 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 107 集：场次、对白、景别、原文依据。"),
    ("juben180/108-ju.md", "gb108.html",
     "第 108 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 108 集：场次、对白、景别、原文依据。"),
    ("juben180/109-ju.md", "gb109.html",
     "第 109 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 109 集：场次、对白、景别、原文依据。"),
    ("juben180/110-ju.md", "gb110.html",
     "第 110 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 110 集：场次、对白、景别、原文依据。"),
    ("juben180/111-ju.md", "gb111.html",
     "第 111 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 111 集：场次、对白、景别、原文依据。"),
    ("juben180/112-ju.md", "gb112.html",
     "第 112 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 112 集：场次、对白、景别、原文依据。"),
    ("juben180/113-ju.md", "gb113.html",
     "第 113 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 113 集：场次、对白、景别、原文依据。"),
    ("juben180/114-ju.md", "gb114.html",
     "第 114 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 114 集：场次、对白、景别、原文依据。"),
    ("juben180/115-ju.md", "gb115.html",
     "第 115 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 115 集：场次、对白、景别、原文依据。"),
    ("juben180/116-ju.md", "gb116.html",
     "第 116 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 116 集：场次、对白、景别、原文依据。"),
    ("juben180/117-ju.md", "gb117.html",
     "第 117 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 117 集：场次、对白、景别、原文依据。"),
    ("juben180/118-ju.md", "gb118.html",
     "第 118 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 118 集：场次、对白、景别、原文依据。"),
    ("juben180/119-ju.md", "gb119.html",
     "第 119 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 119 集：场次、对白、景别、原文依据。"),
    ("juben180/120-ju.md", "gb120.html",
     "第 120 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 120 集：场次、对白、景别、原文依据。"),
    ("juben180/121-ju.md", "gb121.html",
     "第 121 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 121 集：场次、对白、景别、原文依据。"),
    ("juben180/122-ju.md", "gb122.html",
     "第 122 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 122 集：场次、对白、景别、原文依据。"),
    ("juben180/123-ju.md", "gb123.html",
     "第 123 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 123 集：场次、对白、景别、原文依据。"),
    ("juben180/124-ju.md", "gb124.html",
     "第 124 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 124 集：场次、对白、景别、原文依据。"),
    ("juben180/125-ju.md", "gb125.html",
     "第 125 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 125 集：场次、对白、景别、原文依据。"),
    ("juben180/126-ju.md", "gb126.html",
     "第 126 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 126 集：场次、对白、景别、原文依据。"),
    ("juben180/127-ju.md", "gb127.html",
     "第 127 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 127 集：场次、对白、景别、原文依据。"),
    ("juben180/128-ju.md", "gb128.html",
     "第 128 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 128 集：场次、对白、景别、原文依据。"),
    ("juben180/129-ju.md", "gb129.html",
     "第 129 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 129 集：场次、对白、景别、原文依据。"),
    ("juben180/130-ju.md", "gb130.html",
     "第 130 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 130 集：场次、对白、景别、原文依据。"),
    ("juben180/131-ju.md", "gb131.html",
     "第 131 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 131 集：场次、对白、景别、原文依据。"),
    ("juben180/132-ju.md", "gb132.html",
     "第 132 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 132 集：场次、对白、景别、原文依据。"),
    ("juben180/133-ju.md", "gb133.html",
     "第 133 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 133 集：场次、对白、景别、原文依据。"),
    ("juben180/134-ju.md", "gb134.html",
     "第 134 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 134 集：场次、对白、景别、原文依据。"),
    ("juben180/135-ju.md", "gb135.html",
     "第 135 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 135 集：场次、对白、景别、原文依据。"),
    ("juben180/136-ju.md", "gb136.html",
     "第 136 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 136 集：场次、对白、景别、原文依据。"),
    ("juben180/137-ju.md", "gb137.html",
     "第 137 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 137 集：场次、对白、景别、原文依据。"),
    ("juben180/138-ju.md", "gb138.html",
     "第 138 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 138 集：场次、对白、景别、原文依据。"),
    ("juben180/139-ju.md", "gb139.html",
     "第 139 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 139 集：场次、对白、景别、原文依据。"),
    ("juben180/140-ju.md", "gb140.html",
     "第 140 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 140 集：场次、对白、景别、原文依据。"),
    ("juben180/141-ju.md", "gb141.html",
     "第 141 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 141 集：场次、对白、景别、原文依据。"),
    ("juben180/142-ju.md", "gb142.html",
     "第 142 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 142 集：场次、对白、景别、原文依据。"),
    ("juben180/143-ju.md", "gb143.html",
     "第 143 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 143 集：场次、对白、景别、原文依据。"),
    ("juben180/144-ju.md", "gb144.html",
     "第 144 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 144 集：场次、对白、景别、原文依据。"),
    ("juben180/145-ju.md", "gb145.html",
     "第 145 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 145 集：场次、对白、景别、原文依据。"),
    ("juben180/146-ju.md", "gb146.html",
     "第 146 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 146 集：场次、对白、景别、原文依据。"),
    ("juben180/147-ju.md", "gb147.html",
     "第 147 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 147 集：场次、对白、景别、原文依据。"),
    ("juben180/148-ju.md", "gb148.html",
     "第 148 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 148 集：场次、对白、景别、原文依据。"),
    ("juben180/149-ju.md", "gb149.html",
     "第 149 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 149 集：场次、对白、景别、原文依据。"),
    ("juben180/150-ju.md", "gb150.html",
     "第 150 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 150 集：场次、对白、景别、原文依据。"),
    ("juben180/151-ju.md", "gb151.html",
     "第 151 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 151 集：场次、对白、景别、原文依据。"),
    ("juben180/152-ju.md", "gb152.html",
     "第 152 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 152 集：场次、对白、景别、原文依据。"),
    ("juben180/153-ju.md", "gb153.html",
     "第 153 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 153 集：场次、对白、景别、原文依据。"),
    ("juben180/154-ju.md", "gb154.html",
     "第 154 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 154 集：场次、对白、景别、原文依据。"),
    ("juben180/155-ju.md", "gb155.html",
     "第 155 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 155 集：场次、对白、景别、原文依据。"),
    ("juben180/156-ju.md", "gb156.html",
     "第 156 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 156 集：场次、对白、景别、原文依据。"),
    ("juben180/157-ju.md", "gb157.html",
     "第 157 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 157 集：场次、对白、景别、原文依据。"),
    ("juben180/158-ju.md", "gb158.html",
     "第 158 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 158 集：场次、对白、景别、原文依据。"),
    ("juben180/159-ju.md", "gb159.html",
     "第 159 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 159 集：场次、对白、景别、原文依据。"),
    ("juben180/160-ju.md", "gb160.html",
     "第 160 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 160 集：场次、对白、景别、原文依据。"),
    ("juben180/161-ju.md", "gb161.html",
     "第 161 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 161 集：场次、对白、景别、原文依据。"),
    ("juben180/162-ju.md", "gb162.html",
     "第 162 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 162 集：场次、对白、景别、原文依据。"),
    ("juben180/163-ju.md", "gb163.html",
     "第 163 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 163 集：场次、对白、景别、原文依据。"),
    ("juben180/164-ju.md", "gb164.html",
     "第 164 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 164 集：场次、对白、景别、原文依据。"),
    ("juben180/165-ju.md", "gb165.html",
     "第 165 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 165 集：场次、对白、景别、原文依据。"),
    ("juben180/166-ju.md", "gb166.html",
     "第 166 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 166 集：场次、对白、景别、原文依据。"),
    ("juben180/167-ju.md", "gb167.html",
     "第 167 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 167 集：场次、对白、景别、原文依据。"),
    ("juben180/168-ju.md", "gb168.html",
     "第 168 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 168 集：场次、对白、景别、原文依据。"),
    ("juben180/169-ju.md", "gb169.html",
     "第 169 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 169 集：场次、对白、景别、原文依据。"),
    ("juben180/170-ju.md", "gb170.html",
     "第 170 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 170 集：场次、对白、景别、原文依据。"),
    ("juben180/171-ju.md", "gb171.html",
     "第 171 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 171 集：场次、对白、景别、原文依据。"),
    ("juben180/172-ju.md", "gb172.html",
     "第 172 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 172 集：场次、对白、景别、原文依据。"),
    ("juben180/173-ju.md", "gb173.html",
     "第 173 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 173 集：场次、对白、景别、原文依据。"),
    ("juben180/174-ju.md", "gb174.html",
     "第 174 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 174 集：场次、对白、景别、原文依据。"),
    ("juben180/175-ju.md", "gb175.html",
     "第 175 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 175 集：场次、对白、景别、原文依据。"),
    ("juben180/176-ju.md", "gb176.html",
     "第 176 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 176 集：场次、对白、景别、原文依据。"),
    ("juben180/177-ju.md", "gb177.html",
     "第 177 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 177 集：场次、对白、景别、原文依据。"),
    ("juben180/178-ju.md", "gb178.html",
     "第 178 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 178 集：场次、对白、景别、原文依据。"),
    ("juben180/179-ju.md", "gb179.html",
     "第 179 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 179 集：场次、对白、景别、原文依据。"),
    ("juben180/180-ju.md", "gb180.html",
     "第 180 集对白剧本 · 《股路不归》180 集",
     "180 集竖屏短剧第 180 集：场次、对白、景别、原文依据。"),
]


def build_md_page(md_name: str, slug: str, title: str, desc: str) -> str:
    md = (SRC / md_name).read_text(encoding="utf-8")
    body = f"""<article>
<p class="dl"><a href="index.html">← 回短劇改編</a>　·　<a href="src/{md_name}" download>下載 Markdown 原檔</a></p>
{md_to_html(md)}
</article>"""
    return page(title, desc, slug, body, "短劇改編")


def main() -> None:
    (OUT / "index.html").write_text(build_index(), encoding="utf-8")
    (OUT / "ep001.html").write_text(build_ep001(), encoding="utf-8")
    for md_name, slug, title, desc in MD_PAGES:
        (OUT / slug).write_text(build_md_page(md_name, slug, title, desc), encoding="utf-8")
    print("wrote drama/index.html, drama/ep001.html")


if __name__ == "__main__":
    main()