#!/data/data/com.termux/files/usr/bin/bash
# 合成全书：分章 Markdown -> 篇名去重 + 名物注双向超链接 -> 单一 Markdown -> EPUB
# 用法: build_book.sh [项目根目录]
set -euo pipefail

ROOT="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
OUT="$ROOT/dist"
TOOLS="$ROOT/tools"
mkdir -p "$OUT"

MERGED="$OUT/欲经-全文.md"
python3 "$TOOLS/merge_book.py" "$ROOT" > "$MERGED"

n=$(grep -c '^## 第' "$MERGED" || true)
echo "已合并 $n 章（篇名去重 + 名物注超链接）"

# --toc-depth=2 + --split-level=2：目录呈「篇 → 章」树状，每章一个 xhtml
pandoc "$MERGED" \
  -o "$OUT/欲经.epub" \
  --toc --toc-depth=2 \
  --split-level=2 \
  --metadata lang=zh-Hans \
  --metadata title="欲经" \
  --metadata author="婆蹉衍那 造" \
  --epub-title-page=true \
  --css="$ROOT/fonts/book.css" \
  --epub-embed-font="$ROOT/fonts/NotoSansDevanagari-Regular.ttf" \
  --epub-embed-font="$ROOT/fonts/NotoSerif-Regular.ttf" \
  --epub-embed-font="$ROOT/fonts/NotoSerif-Bold.ttf" \
  -f markdown+pipe_tables+footnotes+raw_html

echo "EPUB -> $OUT/欲经.epub"
ls -la "$OUT/欲经.epub"
