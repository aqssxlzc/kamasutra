#!/usr/bin/env python3
"""全书质检：经句覆盖、名物注标记完整性、名物重复出注、译名一致性。
用法: qa.py <项目根目录>"""
import os, re, sys, json, glob, collections

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZH = os.path.join(ROOT, "zh")
idx = {x["id"]: x for x in json.load(open(os.path.join(ROOT, "build/packets/_index.json")))}

# --- 从 glossary.md 读出「标准译名」，用于反查异译 ---
gloss = open(os.path.join(ROOT, "glossary.md"), encoding="utf-8").read()
term_pairs = []
for line in gloss.split("\n"):
    if not line.startswith("|"):
        continue
    cells = [c.strip() for c in line.strip("|").split("|")]
    if len(cells) >= 3 and not set(cells[0]) <= set("-: "):
        cn = cells[2].split("／")[0].split(" / ")[0].strip()
        cn = re.sub(r"[（(].*?[)）]", "", cn).strip()
        if cn and not cn.startswith(("中译", "说明")) and len(cn) <= 8:
            term_pairs.append((cells[1].strip(), cn))

# 已知的常见异译（标准 -> 应避免）。
# 注意：这些只是**提示**，命中不一定有错——注文里为了解释区别而提到异译，
# 或原文本身用词不同（如 surata「交欢」与 saṃprayoga「交合」是两个梵文词，
# 分译是对的），都会命中。逐条看过再判断。
FORBIDDEN = {
    "交合": ["交媾", "性交"],
    "接吻": ["亲吻"],
    "名妓": ["高级妓女", "交际花"],
    "娼妓": ["卖淫女"],
    "四行期": ["四住期"],
}

chapters = sorted(glob.glob(os.path.join(ZH, "[0-9][0-9]-[0-9][0-9].md")))
print(f"=== 质检 {len(chapters)}/36 章 ===\n")

annotated = collections.defaultdict(list)   # 名物中文名 -> [章]
problems = []
rows = []
for f in chapters:
    oid = os.path.basename(f)[:-3]
    t = open(f, encoding="utf-8").read()
    b, c = map(int, oid.split("-"))
    exp = idx[oid]["sutras"]
    nums = sorted({tuple(map(int, n.split("."))) for n in re.findall(r"〔(\d+\.\d+\.\d+)〕", t)})
    having = {n[2] for n in nums if n[0] == b and n[1] == c}
    # 只在与本章编号同篇同章、且不超过本章实际最大句号的范围内查缺。
    # 底本存在「两号同行」「重号」等现象，工作包的计数未必等于实际句数，
    # 故 max(having) 才是本章真正的句末。
    top = max(having) if having else 0
    missing = [i for i in range(1, top + 1) if i not in having]
    extra = [i for i in having if i > exp]

    # 名物注标记 ↔ 条目。
    # 标记只在「译文」段内统计——附识、校注里出现的〔名物注N〕多半是
    # 转引他章的注号（如「已于 1.1 之〔名物注7〕出注」），不是本章的标记。
    # 标记可落在题解或译文里，故自文件头扫到第一个注/附识小节为止。
    body = t
    for stop in ("### 名物注", "### 校注", "### 译者附识"):
        body = body.split(stop, 1)[0]
    # （题解里的标记同样有效——部分章的注锚在题解）
    marks = set(re.findall(r"〔名物注(\d+)〕", body))
    heads = set(re.findall(r"\*\*〔名物注(\d+)〕([^*]+?)\*\*", t))
    head_ids = {m[0] for m in heads}
    orphan_mark = marks - head_ids
    orphan_head = head_ids - marks
    for mid, name in heads:
        annotated[name.strip()].append(oid)

    # 译名一致性
    bad = []
    for std, forbidden in FORBIDDEN.items():
        if std in t:
            for fw in forbidden:
                if fw in t:
                    bad.append(f"{fw}→{std}")

    rows.append((oid, exp, len(having), len(marks), len(heads), missing, extra,
                 sorted(orphan_mark), sorted(orphan_head), bad))

print(f"{'章':7s}{'应有':>5s}{'译出':>5s}{'标记':>5s}{'条目':>5s}  问题")
for oid, exp, hav, nm, nh, missing, extra, om, oh, bad in rows:
    probs = []
    if missing:
        probs.append(f"缺句{missing[:8]}{'…' if len(missing)>8 else ''}")
    if extra:
        probs.append(f"越界{extra[:5]}")
    if om:
        probs.append(f"标记无条目{om}")
    if oh:
        probs.append(f"条目无标记{oh}")
    if bad:
        probs.append("异译:" + ",".join(sorted(set(bad))[:4]))
    print(f"{oid:7s}{exp:5d}{hav:5d}{nm:5d}{nh:5d}  {'; '.join(probs) if probs else '✓'}")
    if probs:
        problems.append((oid, probs))

print("\n=== 名物重复出注（应各只一次）===")
dup = {k: v for k, v in annotated.items() if len(v) > 1}
for k, v in sorted(dup.items()):
    print(f"  {k}: {' '.join(v)}")
if not dup:
    print("  无")

print(f"\n已出注名物 {len(annotated)} 种；有问题的章 {len(problems)} 章")
