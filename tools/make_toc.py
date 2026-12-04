#!/usr/bin/env python3
"""从各章 Markdown 的标题生成全书目次，写回 zh/00-卷首.md 的「# 目次」一节。
用法: make_toc.py <项目根目录>
"""
import os, re, sys, glob

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZH = os.path.join(ROOT, "zh")

books = {}
for f in sorted(glob.glob(os.path.join(ZH, "[0-9][0-9]-[0-9][0-9].md"))):
    oid = os.path.basename(f)[:-3]
    b, c = (int(x) for x in oid.split("-"))
    lines = open(f, encoding="utf-8").read().split("\n")
    h1 = next((l[2:].strip() for l in lines if l.startswith("# ")), "")
    h2 = next((l[3:].strip() for l in lines if l.startswith("## ")), "")
    books.setdefault((b, h1), []).append((c, h2, oid))

out = ["# 目次", ""]
missing = []
CH = {1: 5, 2: 10, 3: 5, 4: 2, 5: 6, 6: 6, 7: 2}
for (b, h1), chs in sorted(books.items()):
    out.append(f"- **{h1}**")
    have = {c for c, _, _ in chs}
    for c in range(1, CH[b] + 1):
        m = [x for x in chs if x[0] == c]
        if m:
            out.append(f"  - {m[0][1]}")
        else:
            out.append(f"  - （第 {c} 章　待译）")
            missing.append(f"{b:02d}-{c:02d}")
for b in CH:
    if not any(k[0] == b for k in books):
        out.append(f"- **第 {b} 篇　（待译）**")
        missing += [f"{b:02d}-{c:02d}" for c in range(1, CH[b] + 1)]
out.append("")

p = os.path.join(ZH, "00-卷首.md")
s = open(p, encoding="utf-8").read()
new_toc = "\n".join(out)
if "# 目次" in s:
    s = re.sub(r"# 目次.*$", new_toc, s, flags=re.S)
else:
    s = s.rstrip() + "\n\n" + new_toc
open(p, "w", encoding="utf-8").write(s)

n_done = sum(len(v) for v in books.values())
print(f"目次已写入 zh/00-卷首.md　（{n_done}/36 章）")
if missing:
    print("待译：" + " ".join(missing))
