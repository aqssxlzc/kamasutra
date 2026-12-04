#!/usr/bin/env python3
"""为单章 Markdown 注入名物注的双向超链接。

用法: add_links.py <章节文件> <id前缀(如 02-03)>

只处理「正文与题解」区间内的标记，以及「名物注」小节内的条目——
「校注」「译者附识」里出现的〔名物注N〕多半是转引他章的注号
（如「已于 1.1 之〔名物注7〕出注」），**不动**，否则会链到不存在的锚点。
"""
import re, sys

# Windows 下 stdio 默认 GBK，正文含 IAST 变音符号时会编码失败
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NOTE_SEC = ("### 名物注", "### 校注", "### 译者附识")

def split_sections(lines):
    """-> (head, notes, tail) 三个行区间。"""
    note_start = note_end = None
    for i, l in enumerate(lines):
        s = l.strip()
        if note_start is None and s.startswith("### 名物注"):
            note_start = i
        elif note_start is not None and note_end is None and (
                s.startswith("### 校注") or s.startswith("### 译者附识")):
            note_end = i
            break
    if note_start is None:
        # 本章无名物注小节：正文止于「校注／附识」之前，其后一律不动。
        cut = next((i for i, l in enumerate(lines)
                    if l.strip().startswith(("### 校注", "### 译者附识"))), len(lines))
        return lines[:cut], [], lines[cut:]
    note_end = note_end if note_end is not None else len(lines)
    return lines[:note_start], lines[note_start:note_end], lines[note_end:]

def main():
    path, prefix = sys.argv[1], sys.argv[2]
    lines = open(path, encoding="utf-8").read().split("\n")
    head, notes, tail = split_sections(lines)

    seen = set()
    def linkify(line):
        def repl(m):
            n = m.group(1)
            if n not in seen:
                seen.add(n)
                return f'<a id="mk-{prefix}-{n}"></a>[〔名物注{n}〕](#mn-{prefix}-{n})'
            return f'[〔名物注{n}〕](#mn-{prefix}-{n})'
        return re.sub(r"〔名物注(\d+)〕", repl, line)

    head = [linkify(l) for l in head]

    out_notes = []
    for l in notes:
        m = re.match(r"^(\s*)\*\*〔名物注(\d+)〕", l)
        if m:
            indent, n = m.group(1), m.group(2)
            l = f'{indent}<a id="mn-{prefix}-{n}"></a>' + l[len(indent):]
            back = f' <sup>[<a href="#mk-{prefix}-{n}">↩</a>]</sup>'
            l = (l.rstrip()[:-2] + "**" + back) if l.rstrip().endswith("**") \
                else l.rstrip() + back
        out_notes.append(l)

    sys.stdout.write("\n".join(head + out_notes + tail))

if __name__ == "__main__":
    main()
