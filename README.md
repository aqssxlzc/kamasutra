# 欲经 · 梵译中

《欲经》（Kāmasūtra，婆蹉衍那造）七篇三十六章的梵译中全书。译文直接译自梵文，逐句标〔篇.章.句〕编号，附名物注、校注与全书附录。

**在线阅读：<https://aqssxlzc.github.io/kamasutra/>**

**下载 EPUB**：<https://github.com/aqssxlzc/kamasutra/releases/latest>（当前发行版 `v.1.0.0-20261205`）

## 内容

全书三十六个章次，依七篇顺序连续编号为 No. 1–36，每章一个页面，可自目录或前后导航阅读：

| 篇 | 梵名 | 章数 |
|---|---|---|
| 第一篇　共通篇 | sādhāraṇa | 5 |
| 第二篇　交合篇 | sāṃprayogika | 10 |
| 第三篇　娶妇篇 | kanyāsamprayuktaka | 5 |
| 第四篇　妻室篇 | bhāryādhikārika | 2 |
| 第五篇　他妇篇 | pāradārika | 6 |
| 第六篇　娼妓篇 | vaiśika | 6 |
| 第七篇　秘要篇 | aupaniṣadika | 2 |

体例：

- 经句逐句译出，句末标〔篇.章.句〕，可回检 Sanskrit Wikisource 与 GRETIL 校本；
- 名物注全书每名物只在首次出现处出注一次，正文与注之间有双向链接；
- 校注记录底本讹字、异读、句读疑难；无问题则不设此目；
- 附译名对照表、名物注索引、节次总表与底本校勘说明。

## 底本

- **正文**：Sanskrit Wikisource《कामसूत्रम्》，七篇三十六章。
- **校勘参**：GRETIL《Kāmasūtra》电子校订本（Jean Fezas 编）。
- **英译参**：Burton / Bhide / Indrajit 1883 年本（Project Gutenberg #27827），仅作理解之助；凡与梵文不合者一律从梵文，并于校注中说明。

## 仓库结构

```
zh/          分章中文译稿（00-卷首、NN-MM 各章、99-附录）
build/       各章工作包（梵文原文、IAST、Burton 英译对照）
src/         底本与校勘资料
tools/       构建与检查脚本
docs/        生成的在线阅读站（GitHub Pages 发布目录）
dist/        合并全文与 EPUB
fonts/       字体与 EPUB 样式
BRIEF.md     译例与工作说明
```

## 构建

### 在线阅读站

依赖 Python 3 与 [Python-Markdown](https://python-markdown.github.io/)：

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install markdown
python tools/build_site.py .
```

输出到 `docs/`，包含首页、36 个章页、译序、附录、全帙页与站点地图。

### EPUB

`tools/build_book.sh` 合并各章并调用 pandoc 生成 `dist/欲经.epub`，需要 pandoc。

## 版权

梵文原典为公有领域文献。中文译文、名物注、校注及本仓库的构建代码，著作权归译者与项目作者所有。
