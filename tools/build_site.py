#!/usr/bin/env python3
"""从 zh/*.md 生成《欲经》在线阅读站（联邦党人文集式的分篇编号站点）。

用法: build_site.py <项目根目录>

输出:
  docs/index.html            书名著录 + 全书目次（No. 1–36）
  docs/ch/NN-MM.html         每章独立页面
  docs/preface.html          译序
  docs/appendix.html         附录（译名表、名物注索引、节次总表、校勘说明）
  docs/full.html             全书连排（打印/离线）
  docs/404.html
  docs/assets/site.css       样式
  docs/assets/fonts/*        天城体与衬线字体
  docs/sitemap.xml, robots.txt, .nojekyll

设计依据: 联邦党人文集（The Federalist Papers）的经典文献编排 ——
每篇连续编号（No. 1…85）、独立成页、页首署编号与题名、全书目次可检索、
正文朴素学术排版。本站以 No. 1–36 对应七篇三十六章，同时保留原书
〔篇.章.句〕经句编号，二者不混用。
"""
import html
import os
import re
import shutil
import subprocess
import sys
import glob

import markdown

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else
                       os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ZH = os.path.join(ROOT, "zh")
TOOLS = os.path.join(ROOT, "tools")
OUT = os.path.join(ROOT, "docs")
CH_OUT = os.path.join(OUT, "ch")
SITE_URL = os.environ.get("KAMA_SITE_URL", "https://aqssxlzc.github.io/kamasutra")

sys.path.insert(0, TOOLS)
from wrap_scripts import wrap_line  # noqa: E402

MD = markdown.Markdown(extensions=["tables", "sane_lists", "attr_list"])

SECTION_IDS = {
    "题解": ("sec-intro", "题解"),
    "译文": ("sec-body", "译文"),
    "名物注": ("sec-notes", "名物注"),
    "校注": ("sec-collation", "校注"),
    "译者附识": ("sec-translator", "译者附识"),
}

FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
<rect width="32" height="32" fill="#f7f3ea"/>
<rect x="7" y="4.5" width="18" height="23" fill="none" stroke="#8a3d22" stroke-width="2"/>
<path d="M11 11h10M11 16h10M11 21h6" stroke="#8a3d22" stroke-width="1.5" stroke-linecap="square"/>
</svg>
"""


def esc(s):
    return html.escape(s, quote=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def md_to_html(text):
    """Markdown -> HTML，包经句编号，包梵文 span。"""
    text = "\n".join(wrap_line(l) for l in text.split("\n"))
    # 经句编号〔1.1.1〕／章末〔1.1〕；名物注号〔名物注N〕不匹配
    text = re.sub(r"〔(\d+\.\d+(?:\.\d+)?)〕",
                  r'<span class="sn">〔\1〕</span>', text)
    MD.reset()
    html_out = MD.convert(text)
    # 宽表在窄屏上溢出，包一层横向滚动容器
    html_out = re.sub(r"(<table>.*?</table>)",
                      r'<div class="table-wrap">\1</div>',
                      html_out, flags=re.S)
    return html_out


def wrap_sections(body_html):
    """把已知的 h3 小节（题解/译文/名物注/校注/附识）包成 <section>。
    其他 h3（如附录的子目）原样保留在所属区间内。"""
    heads = [(m, re.sub(r"<[^>]+>", "", m.group(1)).strip())
             for m in re.finditer(r"<h3>(.*?)</h3>", body_html, re.S)]
    known = [(m, t) for m, t in heads if t in SECTION_IDS]
    if not known:
        return body_html, []
    out, toc, cursor = [], [], 0
    for i, (m, title) in enumerate(known):
        end = known[i + 1][0].start() if i + 1 < len(known) else len(body_html)
        cls, _label = SECTION_IDS[title]
        anchor = cls
        toc.append((anchor, title))
        out.append(body_html[cursor:m.start()])
        out.append(f'<section class="sec {cls}" id="{anchor}">')
        out.append(f'<h3 class="sec-title">{title}</h3>')
        out.append(body_html[m.end():end])
        out.append("</section>")
        cursor = end
    out.append(body_html[cursor:])
    return "".join(out), toc


def add_h2_anchors(body_html):
    """给 h2 加稳定锚点，供附卷页内导航。"""
    links = []
    counter = [0]

    def repl(m):
        counter[0] += 1
        title = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        anchor = f"apx-{counter[0]}"
        links.append((anchor, title))
        return f'<h2 id="{anchor}">{m.group(1)}</h2>'

    return re.sub(r"<h2>(.*?)</h2>", repl, body_html, flags=re.S), links


def strip_leading_heading(text):
    lines = text.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and lines[0].startswith("# "):
        lines.pop(0)
    while lines and not lines[0].strip():
        lines.pop(0)
    return "\n".join(lines)


def parse_chapter(path):
    raw = read(path)
    cid = os.path.basename(path)[:-3]
    lines = raw.split("\n")
    h1_i = next(i for i, l in enumerate(lines) if l.startswith("# "))
    h2_i = next(i for i, l in enumerate(lines) if l.startswith("## "))
    h1, h2 = lines[h1_i].strip(), lines[h2_i].strip()

    m1 = re.match(r"^#\s*(第[一二三四五六七]篇)[　\s]+([^（(]+?)(?:[（(](.+?)[）)])?\s*$", h1)
    if not m1:
        raise ValueError(f"无法解析篇名: {h1} ({path})")
    part_no, part_name, part_iast = m1.group(1), m1.group(2).strip(), (m1.group(3) or "").strip()

    m2 = re.match(r"^##\s*(第[一二三四五六七八九十]+章)[　\s]+(.+?)\s*$", h2)
    if not m2:
        raise ValueError(f"无法解析章名: {h2} ({path})")
    chap_no, chap_name = m2.group(1), m2.group(2).strip()

    i = h2_i + 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    original = ""
    if i < len(lines) and re.match(r"^\*[^*].*\*$", lines[i].strip()):
        original = lines[i].strip().strip("*").strip()
        i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    compare = ""
    if i < len(lines) and lines[i].lstrip().startswith(">"):
        compare = re.sub(r"^\s*>\s?", "", lines[i].strip())
        i += 1
    body = "\n".join(lines[i:]).strip()

    # 名物注双向链接
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "add_links.py"),
                        path, cid], capture_output=True, text=True, check=True,
                       encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    head_before = len("\n".join(lines[:i]))
    linked = r.stdout
    # add_links 输出的前段与原文前段等长，安全地只取正文部分
    body_linked = linked[head_before:].lstrip("\n")
    if not body_linked.strip():
        body_linked = body

    return {
        "cid": cid,
        "part_no": part_no,
        "part_name": part_name,
        "part_iast": part_iast,
        "chap_no": chap_no,
        "chap_name": chap_name,
        "original": original,
        "compare": compare,
        "body_md": body_linked,
    }


def page(title, body, depth=0, desc="", cls="", extra_head=""):
    p = "../" if depth else ""
    return f"""<!doctype html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="book">
<link rel="icon" href="{p}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{p}assets/site.css">
{extra_head}
</head>
<body class="{cls}">
<a class="skip" href="#main">跳到正文</a>
<header class="site-head">
  <a class="brand" href="{p}index.html"><span class="brand-cn">欲经</span><span class="brand-sa">KĀMASŪTRA</span></a>
  <nav aria-label="站点导航">
    <a href="{p}index.html">目次</a>
    <a href="{p}preface.html">译序</a>
    <a href="{p}appendix.html">附卷</a>
    <a href="{p}full.html">全帙</a>
  </nav>
</header>
<main id="main">
{body}
</main>
<footer class="site-foot">
  <p>《欲经》（Kāmasūtra）梵译中 · 七篇三十六章</p>
  <p>本站由 <code>tools/build_site.py</code> 自各章 Markdown 生成；正文以 <code>zh/</code> 各篇为准。</p>
  <p>梵文原典为公有领域文献；译文与校注归本书译者。</p>
</footer>
</body>
</html>
"""


def build_index(chapters):
    parts = {}
    for ch in chapters:
        parts.setdefault((ch["part_no"], ch["part_name"], ch["part_iast"]), []).append(ch)

    blocks = []
    for (pno, pname, piast), chs in parts.items():
        items = []
        for ch in chs:
            items.append(
                f'<li><a href="ch/{ch["cid"]}.html">'
                f'<span class="no">No. {ch["no"]}</span>'
                f'<span class="cn">{esc(ch["chap_no"])}</span>'
                f'<span class="t">{esc(ch["chap_name"])}</span></a></li>')
        iast = f'<em>{esc(piast)}</em>' if piast else ""
        blocks.append(
            f'<section class="toc-book">\n'
            f'<h3><span class="part-no">{esc(pno)}</span> {esc(pname)} {iast}'
            f'<span class="count">{len(chs)} 章</span></h3>\n'
            f'<ol class="toc-list">\n' + "\n".join(items) + "\n</ol>\n</section>")

    ref_links = [
        ("preface.html", "译序", "底本、凡例与读者须知"),
        ("appendix.html", "附录", "译名对照表、名物注索引、节次总表、校勘说明"),
        ("full.html", "全帙连排", "全书单页，适打印或离线保存"),
    ]
    refs = "\n".join(
        f'<li><a href="{href}">{esc(t)}</a><span>{esc(d)}</span></li>'
        for href, t, d in ref_links)

    body = f"""
<div class="home">
<header class="masthead">
  <p class="eyebrow">梵译中全书</p>
  <h1>欲经</h1>
  <p class="latin">KĀMASŪTRA</p>
  <p class="byline">婆蹉衍那（Vātsyāyana） 造</p>
  <p class="byline-sub">七篇 · 三十六章 · 六十四节 · 一千二百五十颂</p>
</header>

<section class="intro" aria-label="导读">
  <p>《欲经》是古印度论「欲」（kāma）这一人生目标的权威论著，成书约在公元二至四世纪。它并非一部孤立的性爱手册，而是一个古代都市男子在其社会关系中的全部情欲事务——从少年就学、成年置宅、结交求偶，到婚姻、婚外与欢场往来。性事的描写只是其中一部分，且始终被安放在社会规制与人生规划的框架之内。</p>
  <p>本译直接译自梵文，逐句系以〔篇.章.句〕编号，可回检 Sanskrit Wikisource 与 GRETIL 校本。Burton 1883 年英译仅作理解之助；凡与梵文不合者，一律从梵文，并于校注中说明。</p>
</section>

<section class="frontmatter" aria-label="卷首">
  <a class="lead-link" href="ch/{chapters[0]["cid"]}.html"><span>自 No. 1 起读</span><strong>{esc(chapters[0]["chap_name"])}</strong></a>
  <a class="lead-link" href="preface.html"><span>译序</span><strong>这是一本什么书</strong></a>
</section>

<section class="toc" aria-labelledby="toc-title">
  <div class="section-head"><h2 id="toc-title">目次</h2>
  <p class="note">No. 1–36 为章次，依七篇顺序连续编号；正文〔1.1.1〕为经句编号，二者不混用。</p></div>
{"".join(blocks)}
</section>

<section class="refs-sec" aria-labelledby="refs-title">
  <h2 id="refs-title">附卷</h2>
  <ul class="refs">
{refs}
  </ul>
</section>

<section class="colophon" aria-labelledby="colophon-title">
  <h2 id="colophon-title">版本</h2>
  <dl>
    <dt>底本</dt><dd>Sanskrit Wikisource《कामसूत्रम्》，七篇三十六章</dd>
    <dt>校勘参</dt><dd>GRETIL《Kāmasūtra》电子校订本（Jean Fezas 编）</dd>
    <dt>英译参</dt><dd>Burton / Bhide / Indrajit 1883 年本（仅作理解之助）</dd>
    <dt>在线</dt><dd>{esc(SITE_URL)}</dd>
  </dl>
</section>
</div>
"""
    return page("欲经 · 婆蹉衍那《欲经》梵译中",
                body, depth=0, cls="home-page",
                desc="《欲经》（Kāmasūtra）梵译中全书：七篇三十六章，逐句编号，含译序、名物注、校注与附录。")


def build_chapter(ch, prev_ch, next_ch, part_siblings):
    body_html = md_to_html(ch["body_md"])
    body_html, sectoc = wrap_sections(body_html)

    siblings = []
    for s in part_siblings:
        cur = ' aria-current="page"' if s["cid"] == ch["cid"] else ""
        siblings.append(
            f'<li><a href="{s["cid"]}.html"{cur}><span class="no">{s["no"]}</span>'
            f'{esc(s["chap_name"])}</a></li>')

    sec_links = "".join(f'<a href="#{a}">{esc(t)}</a>' for a, t in sectoc)

    head_bits = [
        f'<p class="folio">欲经　·　No. {ch["no"]}</p>',
        f'<p class="series">{esc(ch["part_no"])}　{esc(ch["part_name"])}'
        + (f'　<em>{esc(ch["part_iast"])}</em>' if ch["part_iast"] else "")
        + f'　·　{esc(ch["chap_no"])}</p>',
        f'<h1>{esc(ch["chap_name"])}</h1>',
    ]
    if ch["original"]:
        head_bits.append(f'<p class="original">{esc(ch["original"])}</p>')
    if ch["compare"]:
        head_bits.append(f'<p class="compare">{esc(ch["compare"])}</p>')

    pager = '<nav class="pager" aria-label="前后章">'
    if prev_ch:
        pager += (f'<a class="prev" href="{prev_ch["cid"]}.html">'
                  f'<span>No. {prev_ch["no"]}</span><strong>{esc(prev_ch["chap_name"])}</strong></a>')
    else:
        pager += '<span></span>'
    if next_ch:
        pager += (f'<a class="next" href="{next_ch["cid"]}.html">'
                  f'<span>No. {next_ch["no"]}</span><strong>{esc(next_ch["chap_name"])}</strong></a>')
    else:
        pager += '<span></span>'
    pager += "</nav>"

    body = f"""
<div class="layout">
  <article class="text" id="text">
    <header class="text-head">
      {''.join(head_bits)}
    </header>
    <nav class="sec-toc" aria-label="本章小目">{sec_links}</nav>
    {body_html}
    {pager}
  </article>
  <aside class="aside" aria-label="篇内目次">
    <p class="aside-title">{esc(ch["part_no"])}　{esc(ch["part_name"])}</p>
    <ol class="aside-list">
      {''.join(siblings)}
    </ol>
    <a class="aside-all" href="../index.html">全书目次</a>
  </aside>
</div>
"""
    title = f'No. {ch["no"]} · {ch["part_no"]}{ch["chap_no"]} {ch["chap_name"]} — 欲经'
    return page(title, body, depth=1, cls="chapter-page",
                desc=f'{ch["part_name"]}{ch["chap_no"]}{ch["chap_name"]}，婆蹉衍那《欲经》梵译中 No. {ch["no"]}。')


def build_preface(text):
    text = strip_leading_heading(text)
    body_html = md_to_html(text)
    body = f"""
<div class="layout">
  <article class="text">
    <header class="text-head">
      <p class="folio">卷首</p>
      <h1>译序</h1>
    </header>
    {body_html}
  </article>
</div>
"""
    return page("译序 — 欲经", body, depth=0, cls="preface-page",
                desc="《欲经》梵译中的底本说明、凡例与读者须知。")


def build_appendix(text):
    text = strip_leading_heading(text)
    # 附录二的名物注索引原为同页锚点；在站点中位于各章页，改写为跨页链接
    text = re.sub(r"\]\(#mn-(\d{2})-(\d{2})-(\d+)\)",
                  r"](ch/\1-\2.html#mn-\1-\2-\3)", text)
    body_html = md_to_html(text)
    body_html, h2links = add_h2_anchors(body_html)
    body_html, _ = wrap_sections(body_html)
    nav = "".join(f'<a href="#{a}">{esc(t)}</a>' for a, t in h2links)
    body = f"""
<div class="layout">
  <article class="text">
    <header class="text-head">
      <p class="folio">附卷</p>
      <h1>附录</h1>
    </header>
    <nav class="sec-toc" aria-label="附卷小目">{nav}</nav>
    {body_html}
  </article>
</div>
"""
    return page("附录 — 欲经", body, depth=0, cls="appendix-page",
                desc="《欲经》译名对照表、名物注索引、节次总表与底本校勘说明。")


def build_full(chapters, preface_text, appendix_text):
    parts = []
    parts.append('<section class="full-part"><h1>译序</h1>')
    parts.append(md_to_html(strip_leading_heading(preface_text)))
    parts.append("</section>")
    last_part = None
    for ch in chapters:
        if ch["part_no"] != last_part:
            parts.append(f'<section class="full-part full-book"><h1>{esc(ch["part_no"])}　{esc(ch["part_name"])}'
                         + (f'　<em>{esc(ch["part_iast"])}</em>' if ch["part_iast"] else "")
                         + "</h1>")
            last_part = ch["part_no"]
        parts.append(f'<article class="full-chapter" id="{ch["cid"]}">')
        parts.append(f'<p class="folio">No. {ch["no"]}　·　{esc(ch["chap_no"])}</p>')
        parts.append(f'<h2>{esc(ch["chap_name"])}</h2>')
        if ch["original"]:
            parts.append(f'<p class="original">{esc(ch["original"])}</p>')
        parts.append(md_to_html(ch["body_md"]))
        parts.append("</article>")
    parts.append('<section class="full-part"><h1>附录</h1>')
    parts.append(md_to_html(strip_leading_heading(appendix_text)))
    parts.append("</section>")
    body = f"""
<div class="layout">
  <article class="text full-text">
    <header class="text-head">
      <p class="folio">全帙</p>
      <h1>欲经</h1>
      <p class="byline">婆蹉衍那 造</p>
      <p class="compare">全书连排，含译序、三十六章与附录。适打印或离线保存；页面较大，建议在桌面端打开。</p>
    </header>
    {''.join(parts)}
  </article>
</div>
"""
    return page("全帙 — 欲经", body, depth=0, cls="full-page",
                desc="《欲经》梵译中全书单页连排。")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    if not os.path.isdir(ZH):
        sys.exit(f"找不到 {ZH}")

    chapter_files = sorted(glob.glob(os.path.join(ZH, "[0-9][0-9]-[0-9][0-9].md")))
    if not chapter_files:
        sys.exit("没有找到章节文件")

    chapters = [parse_chapter(p) for p in chapter_files]
    chapters.sort(key=lambda c: c["cid"])
    for i, ch in enumerate(chapters, 1):
        ch["no"] = i

    if os.path.isdir(CH_OUT):
        shutil.rmtree(CH_OUT)
    os.makedirs(CH_OUT, exist_ok=True)
    os.makedirs(os.path.join(OUT, "assets", "fonts"), exist_ok=True)

    preface_text = read(os.path.join(ZH, "00-卷首.md"))
    m = re.search(r"^# 译序", preface_text, re.M)
    preface_body = preface_text[m.start():] if m else preface_text
    preface_body = re.sub(r"\n# 目次.*$", "", preface_body, flags=re.S)
    appendix_text = read(os.path.join(ZH, "99-附录.md"))

    # 章页
    index = {ch["cid"]: ch for ch in chapters}
    part_order = []
    for ch in chapters:
        if not part_order or part_order[-1] != ch["part_no"]:
            part_order.append(ch["part_no"])

    for i, ch in enumerate(chapters):
        prev_ch = chapters[i - 1] if i > 0 else None
        next_ch = chapters[i + 1] if i + 1 < len(chapters) else None
        siblings = [c for c in chapters if c["part_no"] == ch["part_no"]]
        write(os.path.join(CH_OUT, f"{ch['cid']}.html"),
              build_chapter(ch, prev_ch, next_ch, siblings))

    write(os.path.join(OUT, "preface.html"), build_preface(preface_body))
    write(os.path.join(OUT, "appendix.html"), build_appendix(appendix_text))
    write(os.path.join(OUT, "full.html"),
          build_full(chapters, preface_body, appendix_text))
    write(os.path.join(OUT, "index.html"), build_index(chapters))

    write(os.path.join(OUT, "404.html"), page(
        "页面不存在 — 欲经",
        '<div class="layout"><article class="text"><header class="text-head">'
        '<p class="folio">404</p><h1>此页不存在</h1></header>'
        '<p>请自<a href="index.html">全书目次</a>再寻。</p></article></div>',
        depth=0, cls="notfound-page", desc="页面不存在"))

    # 静态资源
    shutil.copy(os.path.join(TOOLS, "site.css"),
                os.path.join(OUT, "assets", "site.css"))
    for fn in ("NotoSerif-Regular.ttf", "NotoSerif-Bold.ttf",
               "NotoSansDevanagari-Regular.ttf"):
        src = os.path.join(ROOT, "fonts", fn)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, "assets", "fonts", fn))

    write(os.path.join(OUT, ".nojekyll"), "")
    write(os.path.join(OUT, "favicon.svg"), FAVICON_SVG)
    write(os.path.join(OUT, "robots.txt"), "User-agent: *\nAllow: /\n")
    urls = ["index.html", "preface.html", "appendix.html", "full.html"] + \
           [f"ch/{c['cid']}.html" for c in chapters]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"  <url><loc>{SITE_URL}/{u}</loc></url>")
    sm.append("</urlset>")
    write(os.path.join(OUT, "sitemap.xml"), "\n".join(sm) + "\n")

    # 校验：章数、内部链接
    missing = [c["cid"] for c in chapters if not os.path.exists(
        os.path.join(CH_OUT, f"{c['cid']}.html"))]
    leaks = 0
    for p in glob.glob(os.path.join(CH_OUT, "*.html")) + [
            os.path.join(OUT, "index.html"), os.path.join(OUT, "preface.html"),
            os.path.join(OUT, "appendix.html")]:
        s = read(p)
        if "**" in s or re.search(r"(?m)^#{1,4} ", s):
            leaks += 1
    print(f"已生成 {len(chapters)} 章 → {CH_OUT}")
    print(f"首页 {os.path.join(OUT, 'index.html')}")
    print(f"缺章: {missing or '无'}")
    print(f"疑似未解析的 Markdown 页: {leaks}")


if __name__ == "__main__":
    main()
