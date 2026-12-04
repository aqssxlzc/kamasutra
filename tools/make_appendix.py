#!/usr/bin/env python3
"""生成 zh/99-附录.md：译名对照表 + 名物注索引 + 底本与校勘说明。
用法: make_appendix.py <项目根目录>
"""
import os, re, sys, glob

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZH = os.path.join(ROOT, "zh")

out = ["# 附录", "", "## 附录一　译名对照表", "",
       "本表为全书统一译名。凡例句中首次出现者，译文以「中文（梵文原词）」形式标出，其后只用中文。", ""]

# --- 附录一：译名表（取 glossary.md 的表格）---
gl = open(os.path.join(ROOT, "glossary.md"), encoding="utf-8").read()
for line in gl.split("\n"):
    if line.startswith("#"):
        out.append("### " + line.lstrip("# ").strip())
        out.append("")
    elif line.startswith("|") or (line.strip() and not line.startswith("-")):
        out.append(line)
out.append("")

# --- 附录二：名物注索引（扫各章，列出〔名物注N〕及名称）---
out += ["## 附录二　名物注索引", "",
        "全书神祇、典故人物、学派概念与社会角色的注释，每一名物只在其首次出现的章出注一次。下表按篇章次序列出各注的位置。", ""]
CH = {1: 5, 2: 10, 3: 5, 4: 2, 5: 6, 6: 6, 7: 2}
BOOKNAME = {1: "共通篇", 2: "交合篇", 3: "娶妇篇", 4: "妻室篇", 5: "他妇篇", 6: "娼妓篇", 7: "要秘篇"}
BOOKCN = {1: "第一篇", 2: "第二篇", 3: "第三篇", 4: "第四篇", 5: "第五篇", 6: "第六篇", 7: "第七篇"}
total = 0
for b in sorted(CH):
    rows = []
    for c in range(1, CH[b] + 1):
        f = os.path.join(ZH, f"{b:02d}-{c:02d}.md")
        if not os.path.exists(f):
            continue
        t = open(f, encoding="utf-8").read()
        body = t
        for stop in ("### 校注", "### 译者附识"):
            body = body.split(stop, 1)[0]
        heads = re.findall(r"\*\*〔名物注(\d+)〕([^*]+?)\*\*", body)
        heads = [(int(n), nm.strip().rstrip("。")) for n, nm in heads if nm.strip() not in ("", " ")]
        if heads:
            rows.append((c, heads))
            total += len(heads)
    if rows:
        out.append(f"**{BOOKCN[b]}　{BOOKNAME[b]}**")
        out.append("")
        for c, heads in rows:
            # 条目链回该章注文（锚点由 add_links.py 在正文注入）
            items = "；".join(f"[{nm}](#mn-{b:02d}-{c:02d}-{n})" for n, nm in heads)
            out.append(f"- 第 {c} 章：{items}")
        out.append("")
out.append(f"全书共出名物注 {total} 条。")
out.append("")

# --- 附录三：节次总表（取自 prakarana_index.md，剔除面向译者的「使用规则」）---
prak = open(os.path.join(ROOT, "prakarana_index.md"), encoding="utf-8").read()
body = prak.split("## 第一篇", 1)
out += ["## 附录三　节次（prakaraṇa）总表", "",
        "本表据梵文 1.1.16–1.1.22 婆蹉衍那自述的目次逐条录出，是全书节次最可信的依据。各章「题解」「校注」中所称的「节次总表」即此。", "",
        "**须注意**：本论自称「六十四节」，而下列各篇节数相加实为 **六十七**（5+17+9+8+10+12+6），二者不合，是传世文本的公认疑难，本表照录原文所列，不代为调停。又，节与章的对应，梵文原本并未逐节标明，表中「所属章」系据章末题记推定，凡有异说，各章校注中均已说明。", ""]
if len(body) > 1:
    # 各篇标题降为三级，免得混进「章」一级的目录
    prak_body = "\n## 第一篇" + body[1].rstrip()
    prak_body = prak_body.replace("\n## ", "\n### ").lstrip()
    out.append(prak_body)
out.append("")

# --- 附录四：底本与校勘说明 ---
out += ["## 附录四　底本与校勘说明", "",
 "### 一、本译所据的底本", "",
 "1. **梵文正文**：Sanskrit Wikisource 所收《कामसूत्रम्》（七篇三十六章俱全，含第七篇第二章）。",
 "2. **校勘参照**：GRETIL（Göttingen Register of Electronic Texts in Indian Languages）电子校订本 `sa_vAtsyAyana-kAmasUtra.xml`（Jean Fezas 编，2020-07-31）。该本以 `:` 标记底本阙疑之字，对本译复原讹字极有用。",
 "   **其第七篇的章次标签有误**：GRETIL 把第七篇**第二章**的经句也编为 `7.1.x`，同一文件内因之出现两个 `7.1.4`（一为 `tagara-kuṣṭha-...`，属第一章；一为 `apadravyāṇi vā yojayet`，属第二章）。故其第七篇「无 7.2 之号」**并非内容缺失**，而是数据录入时章节标签未更新。凡涉第七篇的章次，本译一律以 Wikisource 为准；GRETIL 的第七篇编号仅可用于逐句校字，不可用于判定章属。",
 "3. **英译参照**：Burton / Bhide / Indrajit 1883 年本（Project Gutenberg #27827）。**此本仅供理解之助，非翻译依据**——凡与梵文不合者，本译一律从梵文。",
 "",
 "### 二、经句编号的体例", "",
 "- 全书以〔篇.章.句〕标记，如〔2.3.14〕，可逐句回检底本。",
 "- 底本存在**两号同行**（一句之内夹注下一句的号）、**重号**（两句同标一号）、**末号不足**（实有句数多于最大号）三类情形，本译**一律照录，不重新连编**，并在各章「校注」中说明，以免编号与通行本脱节。",
 "- 两项例外：底本**明显脱字致号讹者径改**（如 3.2.10 误作 3.2.1）；底本**脱去的整句而他本有梵文者补出**，并标注来源（如 3.2.1 据 GRETIL 补入）。",
 "",
 "### 三、梵文节次（prakaraṇa）的两套编号", "",
 "本论自称七篇三十六章六十四节，然各篇节数相加实得六十七，二者不合，为传世文本的公认疑难。又，节次有两套编号：本译书末总表按**篇内**编号，而 GRETIL 校本标记用**全书连续号**（1–67）。换算为：第一篇 1–5、第二篇 6–22、第三篇 23–31、第四篇 32–39、第五篇 40–49、第六篇 50–61、第七篇 62–67。",
 "",
 "### 四、梵文底本的文本状况", "",
 "Wikisource 底本间有排印讹误，最典型者为**连声（sandhi）处误植 visarga（`ः`）**，如 `अध्यःअर्धेन` 当作 `adhyardhena`、`दुरःआध्येयत्वात्` 当作 `dur-adhyeyatvāt`。此现象在全书各章普遍存在（GRETIL 相应处多标 `:` 示疑），本译各章「校注」均逐处列出并据文义复原。",
 "",
 "此外，底本尚有章末题记 `citi`（当作 `iti`）、`vātyāyanīye`（当作 `vātsyāyanīye`）一类讹字，以及韵文（颂）句首衍入的 `v` 字，均已校订。",
 "",
 "### 五、Burton 英译本的删改", "",
 "Burton 本为 1883 年 Kama Shastra Society 的「限定发行」本，其序言自称对「不堪刊行之处」有所处置。本译在逐句对勘中发现其**删节、改写、委婉化乃至译反**之处甚多，凡有发现，均于各章「校注」或「译者附识」中指明，并以梵文为准。读者若手边有 Burton 本，正可对照。",
 ""]

p = os.path.join(ZH, "99-附录.md")
open(p, "w", encoding="utf-8").write("\n".join(out))
print(f"附录已写入 {p}　（名物注 {total} 条）")
