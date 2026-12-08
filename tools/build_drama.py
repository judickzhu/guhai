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

<h2>对白剧本（按原著逐回改编）</h2>
<p>180 集 × 3 分鐘，<b>一回一集</b>，每集都標明對應原著哪一回、哪些原句。
格式：劇本式（場次／景／動作／對白／括號提示），保留原著第一人稱自白，畫外音＋對白並用。</p>
<p class="dl">
<b>第 1 集</b>　<a href="ju001.html">夢繞股海冬夜長</a>　·　<a href="src/juben/001-ju.md">md</a><br>
<b>第 2 集</b>　<a href="ju002.html">股海滄桑見浮沉</a>　·　<a href="src/juben/002-ju.md">md</a><br>
<b>第 3 集</b>　<a href="ju003.html">衡山夜半叉頭聲</a>　·　<a href="src/juben/003-ju.md">md</a><br>
<b>第 4 集</b>　<a href="ju004.html">股海冬深憶故牛</a>　·　<a href="src/juben/004-ju.md">md</a><br>
<b>第 5 集</b>　<a href="ju005.html">心戰股海憶父恩</a>　·　<a href="src/juben/005-ju.md">md</a><br>
<b>第 6 集</b>　<a href="ju006.html">峰巔收韁身自輕</a>　·　<a href="src/juben/006-ju.md">md</a><br>
<b>第 7 集</b>　<a href="ju007.html">除夕股海話歸程</a>　·　<a href="src/juben/007-ju.md">md</a><br>
<b>第 8 集</b>　<a href="ju008.html">雪夜歸鄉思股海</a>　·　<a href="src/juben/008-ju.md">md</a><br>
<b>第 9 集</b>　<a href="ju009.html">父子爐前憶股潮</a>　·　<a href="src/juben/009-ju.md">md</a><br>
<b>第 10 集</b>　<a href="ju010.html">煤油燈下話滄桑</a>　·　<a href="src/juben/010-ju.md">md</a><br>
<b>第 11 集</b>　<a href="ju011.html">村口別父赴股海</a>　·　<a href="src/juben/011-ju.md">md</a><br>
<b>第 12 集</b>　<a href="ju012.html">萬人搶籌我獨清</a>　·　<a href="src/juben/012-ju.md">md</a><br>
<b>第 13 集</b>　<a href="ju013.html">跳空驚瀾獨醒時</a>　·　<a href="src/juben/013-ju.md">md</a><br>
<b>第 14 集</b>　<a href="ju014.html">股海虛火 K 線涼</a>　·　<a href="src/juben/014-ju.md">md</a><br>
</p>
<details><summary>展開第 15–130 集（116 集）</summary>
<p class="dl">
<b>第 15 集</b>　<a href="ju015.html">回光返照梦难眠</a>　·　<a href="src/juben/015-ju.md">md</a><br>
<b>第 16 集</b>　<a href="ju016.html">密谋托市夜深沉</a>　·　<a href="src/juben/016-ju.md">md</a><br>
<b>第 17 集</b>　<a href="ju017.html">夜设奇局梦白发</a>　·　<a href="src/juben/017-ju.md">md</a><br>
<b>第 18 集</b>　<a href="ju018.html">杀手整装布陷阱</a>　·　<a href="src/juben/018-ju.md">md</a><br>
<b>第 19 集</b>　<a href="ju019.html">暗涌浙资夜梦惊</a>　·　<a href="src/juben/019-ju.md">md</a><br>
<b>第 20 集</b>　<a href="ju020.html">破千五布连环计</a>　·　<a href="src/juben/020-ju.md">md</a><br>
<b>第 21 集</b>　<a href="ju021.html">断珠惊魂沪上夜</a>　·　<a href="src/juben/021-ju.md">md</a><br>
<b>第 22 集</b>　<a href="ju022.html">灯红酒绿夜筹谋</a>　·　<a href="src/juben/022-ju.md">md</a><br>
<b>第 23 集</b>　<a href="ju023.html">晨筹低吸午砸盘</a>　·　<a href="src/juben/023-ju.md">md</a><br>
<b>第 24 集</b>　<a href="ju024.html">驚魂周五急出倉</a>　·　<a href="src/juben/024-ju.md">md</a><br>
<b>第 25 集</b>　<a href="ju025.html">黃昏出盡滿倉愁</a>　·　<a href="src/juben/025-ju.md">md</a><br>
<b>第 26 集</b>　<a href="ju026.html">酒酣论股测人心</a>　·　<a href="src/juben/026-ju.md">md</a><br>
<b>第 27 集</b>　<a href="ju027.html">酒吧夜話全民兵</a>　·　<a href="src/juben/027-ju.md">md</a><br>
<b>第 28 集</b>　<a href="ju028.html">苦咖座中听涨声</a>　·　<a href="src/juben/028-ju.md">md</a><br>
<b>第 29 集</b>　<a href="ju029.html">钟鸣惊梦停报单</a>　·　<a href="src/juben/029-ju.md">md</a><br>
<b>第 30 集</b>　<a href="ju030.html">哀乐忆父股海愁</a>　·　<a href="src/juben/030-ju.md">md</a><br>
<b>第 31 集</b>　<a href="ju031.html">夜听人言谋退路</a>　·　<a href="src/juben/031-ju.md">md</a><br>
<b>第 32 集</b>　<a href="ju032.html">冬晨股海起波澜</a>　·　<a href="src/juben/032-ju.md">md</a><br>
<b>第 33 集</b>　<a href="ju033.html">笑看資潮逐浪高</a>　·　<a href="src/juben/033-ju.md">md</a><br>
<b>第 34 集</b>　<a href="ju034.html">春野爭田悟股場</a>　·　<a href="src/juben/034-ju.md">md</a><br>
<b>第 35 集</b>　<a href="ju035.html">卅点低开梦碎时</a>　·　<a href="src/juben/035-ju.md">md</a><br>
<b>第 36 集</b>　<a href="ju036.html">股海翻云出货忙</a>　·　<a href="src/juben/036-ju.md">md</a><br>
<b>第 37 集</b>　<a href="ju037.html">独倚阳台望寒星</a>　·　<a href="src/juben/037-ju.md">md</a><br>
<b>第 38 集</b>　<a href="ju038.html">狼来三唤人犹醉</a>　·　<a href="src/juben/038-ju.md">md</a><br>
<b>第 39 集</b>　<a href="ju039.html">诱多砸盘路不归</a>　·　<a href="src/juben/039-ju.md">md</a><br>
<b>第 40 集</b>　<a href="ju040.html">跌市拉红戏众生</a>　·　<a href="src/juben/040-ju.md">md</a><br>
<b>第 41 集</b>　<a href="ju041.html">三震急抛哀乐眠</a>　·　<a href="src/juben/041-ju.md">md</a><br>
<b>第 42 集</b>　<a href="ju042.html">红盘如饵钓浮沉</a>　·　<a href="src/juben/042-ju.md">md</a><br>
<b>第 43 集</b>　<a href="ju043.html">哀乐低回股海长</a>　·　<a href="src/juben/043-ju.md">md</a><br>
<b>第 44 集</b>　<a href="ju044.html">砸破千二誘眾生</a>　·　<a href="src/juben/044-ju.md">md</a><br>
<b>第 45 集</b>　<a href="ju045.html">千点疯涨血雨腥</a>　·　<a href="src/juben/045-ju.md">md</a><br>
<b>第 46 集</b>　<a href="ju046.html">血雨腥风葬股魂</a>　·　<a href="src/juben/046-ju.md">md</a><br>
<b>第 47 集</b>　<a href="ju047.html">哀曲繞梁夜謀深</a>　·　<a href="src/juben/047-ju.md">md</a><br>
<b>第 48 集</b>　<a href="ju048.html">静安寺前股海潮</a>　·　<a href="src/juben/048-ju.md">md</a><br>
<b>第 49 集</b>　<a href="ju049.html">破千四陽線如刀</a>　·　<a href="src/juben/049-ju.md">md</a><br>
<b>第 50 集</b>　<a href="ju050.html">晴日高开暗出货</a>　·　<a href="src/juben/050-ju.md">md</a><br>
<b>第 51 集</b>　<a href="ju051.html">哀乐声中别股海</a>　·　<a href="src/juben/051-ju.md">md</a><br>
<b>第 52 集</b>　<a href="ju052.html">海畔觀潮識盈虛</a>　·　<a href="src/juben/052-ju.md">md</a><br>
<b>第 53 集</b>　<a href="ju053.html">卸甲收官看众生</a>　·　<a href="src/juben/053-ju.md">md</a><br>
<b>第 54 集</b>　<a href="ju054.html">口脂书血记归期</a>　·　<a href="src/juben/054-ju.md">md</a><br>
<b>第 55 集</b>　<a href="ju055.html">独饮还乡步夜山</a>　·　<a href="src/juben/055-ju.md">md</a><br>
<b>第 56 集</b>　<a href="ju056.html">山道夜話憶童年</a>　·　<a href="src/juben/056-ju.md">md</a><br>
<b>第 57 集</b>　<a href="ju057.html">别却青苗入市寒</a>　·　<a href="src/juben/057-ju.md">md</a><br>
<b>第 58 集</b>　<a href="ju058.html">山村歸途念姐恩</a>　·　<a href="src/juben/058-ju.md">md</a><br>
<b>第 59 集</b>　<a href="ju059.html">村口望断慈父影</a>　·　<a href="src/juben/059-ju.md">md</a><br>
<b>第 60 集</b>　<a href="ju060.html">黄浦江畔夜布局</a>　·　<a href="src/juben/060-ju.md">md</a><br>
<b>第 61 集</b>　<a href="ju061.html">暗燈哀樂布虛實</a>　·　<a href="src/juben/061-ju.md">md</a><br>
<b>第 62 集</b>　<a href="ju062.html">股海翻雲夜獨行</a>　·　<a href="src/juben/062-ju.md">md</a><br>
<b>第 63 集</b>　<a href="ju063.html">月临黄浦夜藏锋</a>　·　<a href="src/juben/063-ju.md">md</a><br>
<b>第 64 集</b>　<a href="ju064.html">谣风催涨暗抛筹</a>　·　<a href="src/juben/064-ju.md">md</a><br>
<b>第 65 集</b>　<a href="ju065.html">哀乐涤心探虚实</a>　·　<a href="src/juben/065-ju.md">md</a><br>
<b>第 66 集</b>　<a href="ju066.html">股海沉浮一碗麵</a>　·　<a href="src/juben/066-ju.md">md</a><br>
<b>第 67 集</b>　<a href="ju067.html">夜宴谋成独怅然</a>　·　<a href="src/juben/067-ju.md">md</a><br>
<b>第 68 集</b>　<a href="ju068.html">冲高回落山洪近</a>　·　<a href="src/juben/068-ju.md">md</a><br>
<b>第 69 集</b>　<a href="ju069.html">股海孤眠听妄言</a>　·　<a href="src/juben/069-ju.md">md</a><br>
<b>第 70 集</b>　<a href="ju070.html">酒醒麻局悟股机</a>　·　<a href="src/juben/070-ju.md">md</a><br>
<b>第 71 集</b>　<a href="ju071.html">鹤颈折时千点寒</a>　·　<a href="src/juben/071-ju.md">md</a><br>
<b>第 72 集</b>　<a href="ju072.html">申江夜筹护千点</a>　·　<a href="src/juben/072-ju.md">md</a><br>
<b>第 73 集</b>　<a href="ju073.html">寒夜谋破千点关</a>　·　<a href="src/juben/073-ju.md">md</a><br>
<b>第 74 集</b>　<a href="ju074.html">千点失守老妪惊</a>　·　<a href="src/juben/074-ju.md">md</a><br>
<b>第 75 集</b>　<a href="ju075.html">静安寺前泪染襟</a>　·　<a href="src/juben/075-ju.md">md</a><br>
<b>第 76 集</b>　<a href="ju076.html">哀乐声中谋千点</a>　·　<a href="src/juben/076-ju.md">md</a><br>
<b>第 77 集</b>　<a href="ju077.html">双阴如碑血未干</a>　·　<a href="src/juben/077-ju.md">md</a><br>
<b>第 78 集</b>　<a href="ju078.html">谣传救市股海惊</a>　·　<a href="src/juben/078-ju.md">md</a><br>
<b>第 79 集</b>　<a href="ju079.html">洗盘建仓雨转晴</a>　·　<a href="src/juben/079-ju.md">md</a><br>
<b>第 80 集</b>　<a href="ju080.html">夜雨江湖谋冷暖</a>　·　<a href="src/juben/080-ju.md">md</a><br>
<b>第 81 集</b>　<a href="ju081.html">股评喧嚣人独醒</a>　·　<a href="src/juben/081-ju.md">md</a><br>
<b>第 82 集</b>　<a href="ju082.html">自拉自唱建仓难</a>　·　<a href="src/juben/082-ju.md">md</a><br>
<b>第 83 集</b>　<a href="ju083.html">温水煮蛙破僵局</a>　·　<a href="src/juben/083-ju.md">md</a><br>
<b>第 84 集</b>　<a href="ju084.html">静水藏锋守盘局</a>　·　<a href="src/juben/084-ju.md">md</a><br>
<b>第 85 集</b>　<a href="ju085.html">万骨功成独怅然</a>　·　<a href="src/juben/085-ju.md">md</a><br>
<b>第 86 集</b>　<a href="ju086.html">弄堂独行闻雪崩</a>　·　<a href="src/juben/086-ju.md">md</a><br>
<b>第 87 集</b>　<a href="ju087.html">地量收阳蓄深机</a>　·　<a href="src/juben/087-ju.md">md</a><br>
<b>第 88 集</b>　<a href="ju088.html">拉抬打压测浮沉</a>　·　<a href="src/juben/088-ju.md">md</a><br>
<b>第 89 集</b>　<a href="ju089.html">孤影临江谋决战</a>　·　<a href="src/juben/089-ju.md">md</a><br>
<b>第 90 集</b>　<a href="ju090.html">第九十一回</a>　·　<a href="src/juben/090-ju.md">md</a><br>
<b>第 91 集</b>　<a href="ju091.html">醉醒思亲对股潮</a>　·　<a href="src/juben/091-ju.md">md</a><br>
<b>第 92 集</b>　<a href="ju092.html">蛇夢縈心股海狂</a>　·　<a href="src/juben/092-ju.md">md</a><br>
<b>第 93 集</b>　<a href="ju093.html">人氣如潮人將散</a>　·　<a href="src/juben/093-ju.md">md</a><br>
<b>第 94 集</b>　<a href="ju094.html">砸盘洗筹隐忧长</a>　·　<a href="src/juben/094-ju.md">md</a><br>
<b>第 95 集</b>　<a href="ju095.html">惊涛股海孤舟撑</a>　·　<a href="src/juben/095-ju.md">md</a><br>
<b>第 96 集</b>　<a href="ju096.html">衡山夜酌定沉浮</a>　·　<a href="src/juben/096-ju.md">md</a><br>
<b>第 97 集</b>　<a href="ju097.html">独斟哀乐夜未央</a>　·　<a href="src/juben/097-ju.md">md</a><br>
<b>第 98 集</b>　<a href="ju098.html">满城喊涨我独抛</a>　·　<a href="src/juben/098-ju.md">md</a><br>
<b>第 99 集</b>　<a href="ju099.html">情义冲天收长阳</a>　·　<a href="src/juben/099-ju.md">md</a><br>
<b>第 100 集</b>　<a href="ju100.html">冷雨操盘杀机藏</a>　·　<a href="src/juben/100-ju.md">md</a><br>
<b>第 101 集</b>　<a href="ju101.html">翻云覆雨股海惊</a>　·　<a href="src/juben/101-ju.md">md</a><br>
<b>第 102 集</b>　<a href="ju102.html">股海危局谋砥柱</a>　·　<a href="src/juben/102-ju.md">md</a><br>
<b>第 103 集</b>　<a href="ju103.html">豪饮释嫌谋退兵</a>　·　<a href="src/juben/103-ju.md">md</a><br>
<b>第 104 集</b>　<a href="ju104.html">千金一诺转头空</a>　·　<a href="src/juben/104-ju.md">md</a><br>
<b>第 105 集</b>　<a href="ju105.html">蓝筹初兴股海波</a>　·　<a href="src/juben/105-ju.md">md</a><br>
<b>第 106 集</b>　<a href="ju106.html">雪崩驚魂鎖局深</a>　·　<a href="src/juben/106-ju.md">md</a><br>
<b>第 107 集</b>　<a href="ju107.html">噩梦惊魂筹大计</a>　·　<a href="src/juben/107-ju.md">md</a><br>
<b>第 108 集</b>　<a href="ju108.html">红房夜宴谋推涨</a>　·　<a href="src/juben/108-ju.md">md</a><br>
<b>第 109 集</b>　<a href="ju109.html">夜阑把盏话浮沉</a>　·　<a href="src/juben/109-ju.md">md</a><br>
<b>第 110 集</b>　<a href="ju110.html">股海屠牛夜话长</a>　·　<a href="src/juben/110-ju.md">md</a><br>
<b>第 111 集</b>　<a href="ju111.html">十字星照人间路</a>　·　<a href="src/juben/111-ju.md">md</a><br>
<b>第 112 集</b>　<a href="ju112.html">夜读红楼悟机心</a>　·　<a href="src/juben/112-ju.md">md</a><br>
<b>第 113 集</b>　<a href="ju113.html">浴读红楼悟杀机</a>　·　<a href="src/juben/113-ju.md">md</a><br>
<b>第 114 集</b>　<a href="ju114.html">砸盘惊魂洗浮筹</a>　·　<a href="src/juben/114-ju.md">md</a><br>
<b>第 115 集</b>　<a href="ju115.html">夜宿水乡听蛙声</a>　·　<a href="src/juben/115-ju.md">md</a><br>
<b>第 116 集</b>　<a href="ju116.html">水乡鼓乐涤尘心</a>　·　<a href="src/juben/116-ju.md">md</a><br>
<b>第 117 集</b>　<a href="ju117.html">阴线高悬引狂潮</a>　·　<a href="src/juben/117-ju.md">md</a><br>
<b>第 118 集</b>　<a href="ju118.html">高台沽货笑泪间</a>　·　<a href="src/juben/118-ju.md">md</a><br>
<b>第 119 集</b>　<a href="ju119.html">阴线蓄势夜筹谋</a>　·　<a href="src/juben/119-ju.md">md</a><br>
<b>第 120 集</b>　<a href="ju120.html">雨中哀乐倒仓时</a>　·　<a href="src/juben/120-ju.md">md</a><br>
<b>第 121 集</b>　<a href="ju121.html">股海陰雲夢飛山</a>　·　<a href="src/juben/121-ju.md">md</a><br>
<b>第 122 集</b>　<a href="ju122.html">晴空股海千层浪</a>　·　<a href="src/juben/122-ju.md">md</a><br>
<b>第 123 集</b>　<a href="ju123.html">股海狂潮夜运筹</a>　·　<a href="src/juben/123-ju.md">md</a><br>
<b>第 124 集</b>　<a href="ju124.html">晴日股海暗潮生</a>　·　<a href="src/juben/124-ju.md">md</a><br>
<b>第 125 集</b>　<a href="ju125.html">夜释私仇心自宽</a>　·　<a href="src/juben/125-ju.md">md</a><br>
<b>第 126 集</b>　<a href="ju126.html">古镇月明别宴长</a>　·　<a href="src/juben/126-ju.md">md</a><br>
<b>第 127 集</b>　<a href="ju127.html">哀乐声中收巨阳</a>　·　<a href="src/juben/127-ju.md">md</a><br>
<b>第 128 集</b>　<a href="ju128.html">一夕狂澜万家泪</a>　·　<a href="src/juben/128-ju.md">md</a><br>
<b>第 129 集</b>　<a href="ju129.html">股海雪崩钟摆停</a>　·　<a href="src/juben/129-ju.md">md</a><br>
<b>第 130 集</b>　<a href="ju130.html">泪别沪上熊途遥</a>　·　<a href="src/juben/130-ju.md">md</a><br>
</p>
</details>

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