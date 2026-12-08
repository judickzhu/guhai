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
<b>第 14 集</b>　<a href="ju014.html">股海虛火 K 線涼</a>　·　<a href="src/juben/014-ju.md">md</a>
</p>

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