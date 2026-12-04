#!/usr/bin/env python3
"""Build one translation work-packet per chapter:
   Sanskrit (Devanagari + IAST) + Burton 1883 English section.
Usage: prep_packets.py <src_dir> <packet_out_dir> [glossary_dir]
"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deva2iast import tr

DEV_DIGITS = {c: str(i) for i, c in enumerate("०१२३४५६७८९")}
def devnum(s): return "".join(DEV_DIGITS.get(c, c) for c in s)

def clean_wiki(raw):
    w = re.sub(r"\{\{header.*?\}\}", "", raw, flags=re.S)
    w = re.sub(r"\{\{[^}]*\}\}", "", w)
    for a, b in (("<poem>", ""), ("</poem>", ""), ("<br>", "\n"), ("<br/>", "\n")):
        w = w.replace(a, b)
    w = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", w)
    w = re.sub(r"\[\[([^\]]*)\]\]", r"\1", w)
    w = re.sub(r"\[\[(Category|वर्गः):[^\]]*\]\]", "", w)
    return w

def parse_chapter(path):
    txt = clean_wiki(open(path, encoding="utf-8").read())
    sutras, residue = [], []
    for line in txt.split("\n"):
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"\(\(\d+\)\)", "", line)
        m = re.match(r"^(.*?)\s*॥\s*([०-९.]+)\s*॥\s*$", line)
        if m:
            body, num = m.group(1).strip(), devnum(m.group(2)).strip()
            body = re.sub(r"\s+", " ", body).strip(" .।")
            if re.match(r"^\d+\.\d+\.\d+$", num):
                sutras.append((num, body))
                continue
            residue.append((num, body))
        else:
            body = re.sub(r"\s+", " ", line).strip(" .।")
            if body:
                residue.append(("", body))
    return sutras, residue

def roman_to_int(r):
    """Roman numeral -> int, for any numeral up to a few dozen."""
    vals = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    tot, prev = 0, 0
    for ch in reversed(r.upper()):
        v = vals.get(ch, 0)
        tot += -v if v < prev else v
        prev = max(prev, v)
    return tot

def romnum(r):
    """Roman numeral -> int (local, robust)."""
    return ROMVAL.get(r, 0) or roman_to_int(r)

ROMAN = ["0", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
ROMVAL = {r: i for i, r in enumerate(ROMAN)}
def rom(n): return ROMAN[n]

def burton_sections(gut_path):
    lines = open(gut_path, encoding="utf-8", errors="replace").read().split("\n")
    lines = lines[:next((i for i, l in enumerate(lines)
                         if l.startswith("*** END OF THE PROJECT GUTENBERG")), len(lines))]
    start = next(i for i, l in enumerate(lines)
                 if l.strip() == "PART I." and i > 400)
    sec, part, chap, buf, n = {}, None, None, [], 0
    def close():
        if part and chap:
            sec[(romnum(part), int(chap))] = "\n".join(buf).strip()
    for l in lines[start:]:
        s = l.strip()
        m = re.match(r"^PART ([IVX]+)\.$", s)
        if m:
            close(); part, chap, buf, n = m.group(1), None, [], 0; continue
        m = re.match(r"^CHAPTER ([IVX]+)\.", s)
        if m and part:
            # The Gutenberg text misprints Part II's "CHAPTER IX." as
            # "CHAPTER XI."; correct it. Otherwise trust the numeral, since
            # Part I's body starts at Chapter II (Chapter I is the TOC).
            v = roman_to_int(m.group(1))
            if romnum(part) == 2 and v == 11:
                v = 9
            close(); chap = str(v); buf = []; continue
        if chap:
            buf.append(l)
    close()
    # trim trailing matter + any stray colophon
    for k, v in list(sec.items()):
        for cut in ("CONCLUDING REMARKS.", "APPENDIX", "INDEX."):
            i = v.find(cut)
            if i > 200:
                v = v[:i]
        sec[k] = v.rstrip()
    return sec

def main():
    src, out = sys.argv[1], sys.argv[2]
    wsa, gut = os.path.join(src, "wsa"), os.path.join(src, "pg27827.txt")
    os.makedirs(out, exist_ok=True)
    sec = burton_sections(gut)
    root = os.path.dirname(os.path.dirname(os.path.abspath(out)))
    refs = []
    for name in ("glossary.md", "notes_names.md"):
        p = os.path.join(root, name)
        if os.path.exists(p):
            refs.append(p)
    CH = {1: 5, 2: 10, 3: 5, 4: 2, 5: 6, 6: 6, 7: 2}
    index = []
    for b, nch in CH.items():
        for c in range(1, nch + 1):
            sutras, residue = parse_chapter(os.path.join(wsa, f"{b:02d}-{c:02d}.wiki"))
            bt = sec.get((b, c), "(Burton 1883 无对应章节)")
            name = f"{b:02d}-{c:02d}"
            with open(os.path.join(out, name + ".md"), "w", encoding="utf-8") as fh:
                fh.write(f"# PACKET {b}.{c}  (book {b}, chapter {c})\n\n")
                fh.write(f"## A. Sanskrit — {len(sutras)} sūtras (Devanagari / IAST)\n\n")
                for num, body in sutras:
                    fh.write(f"{num}\t{body}\n\tsa: {tr(body)}\n")
                if residue:
                    fh.write("\n## A2. Colophon / residue\n\n")
                    for num, body in residue:
                        fh.write(f"[{num}] {body}\n")
                fh.write(f"\n## B. Burton 1883 English (Part {rom(b)} Ch {rom(c)}) — crib only\n\n")
                fh.write(bt + "\n")
            index.append({"id": name, "book": b, "chapter": c,
                          "sutras": len(sutras), "burton_bytes": len(bt)})
    json.dump(index, open(os.path.join(out, "_index.json"), "w"), ensure_ascii=False, indent=1)
    tot = sum(i["sutras"] for i in index)
    print(f"{len(index)} packets -> {out}   (total sūtras {tot})")
    print("refs:", [os.path.basename(r) for r in refs])

if __name__ == "__main__":
    main()
