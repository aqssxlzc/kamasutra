#!/usr/bin/env python3
"""合并全书并注入名物注超链接，输出到 stdout。

与逐章 cat 的差别：**同一篇的篇名（# 一级标题）只在首章出一次**，
其后各章略去重复的篇名，使 pandoc 生成的目录呈「篇 → 章」的树状结构。
分章文件本身不受影响，各自仍是完整的（仍带篇名）。

用法: merge_book.py <项目根目录>
"""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wrap_scripts import wrap_line

ROOT = sys.argv[1]
ZH = os.path.join(ROOT, "zh")
TOOLS = os.path.join(ROOT, "tools")

def add_links(path, cid):
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "add_links.py"), path, cid],
                       capture_output=True, text=True, check=True,
                       encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return r.stdout

out = []
front = os.path.join(ZH, "00-卷首.md")
if os.path.exists(front):
    out.append(open(front, encoding="utf-8").read().rstrip())

chapters = sorted(f for f in os.listdir(ZH) if re.fullmatch(r"\d\d-\d\d\.md", f))
last_h1 = None
for fn in chapters:
    cid = fn[:-3]
    text = add_links(os.path.join(ZH, fn), cid)
    # 天城体与梵文转写包进 span，供内嵌字体渲染
    text = "\n".join(wrap_line(l) for l in text.split("\n"))
    lines = text.split("\n")
    # 定位一级标题行
    h1 = next((i for i, l in enumerate(lines) if l.startswith("# ")), None)
    if h1 is not None and lines[h1] == last_h1:
        lines = lines[:h1] + lines[h1 + 1:]        # 与上章同篇，去掉重复篇名
    elif h1 is not None:
        last_h1 = lines[h1]
    out.append("\n".join(lines).strip())

apx = os.path.join(ZH, "99-附录.md")
if os.path.exists(apx):
    apx_text = open(apx, encoding="utf-8").read().rstrip()
    out.append("\n".join(wrap_line(l) for l in apx_text.split("\n")))

sys.stdout.write("\n\n".join(out) + "\n")
