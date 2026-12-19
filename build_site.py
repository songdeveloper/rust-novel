# -*- coding: utf-8 -*-
"""Build static chapter pages and TOC for the 锈墟 novel repository."""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "原文.md"

CN_DIGITS = {
    "零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}


def cn_to_int(text: str) -> int:
    text = text.strip()
    if text.isdigit():
        return int(text)
    if "百" in text:
        parts = text.split("百")
        hundreds = CN_DIGITS.get(parts[0], 1) if parts[0] else 1
        rest = parts[1]
        if not rest:
            return hundreds * 100
        if rest.startswith("零"):
            return hundreds * 100 + CN_DIGITS.get(rest[1], 0)
        if rest.startswith("十"):
            return hundreds * 100 + 10 + (CN_DIGITS.get(rest[1], 0) if len(rest) > 1 else 0)
        if "十" in rest:
            a, b = rest.split("十")
            return hundreds * 100 + CN_DIGITS.get(a, 1) * 10 + CN_DIGITS.get(b, 0)
        return hundreds * 100 + CN_DIGITS.get(rest, 0)
    if "十" in text:
        a, b = text.split("十")
        return (CN_DIGITS.get(a, 1) if a else 1) * 10 + (CN_DIGITS.get(b, 0) if b else 0)
    return CN_DIGITS.get(text, 0)


def inline_markdown(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return text


def count_chars(text: str) -> int:
    cleaned = re.sub(r"[#*`>\-\[\]\(\)]", "", text)
    return len(re.sub(r"\s+", "", cleaned))


def parse_chapters(markdown: str):
    lines = markdown.splitlines()
    chapters = []
    current = None
    for raw in lines:
        line = raw.strip()
        m = re.match(r"^##\s*第([零〇一二两三四五六七八九十百0-9]+)章\s*(.*)$", line)
        if m:
            if current:
                chapters.append(current)
            number = cn_to_int(m.group(1))
            title = m.group(2).strip()
            current = {
                "number": number,
                "title": f"第{cn_number(number)}章 {title}",
                "raw_title": title,
                "paragraphs": [],
            }
            continue
        if current is not None:
            if line.startswith("## "):
                chapters.append(current)
                current = None
                continue
            if line == "---":
                continue
            if line:
                current["paragraphs"].append(line)
    if current:
        chapters.append(current)
    chapters.sort(key=lambda x: x["number"])
    return chapters


def cn_number(n: int) -> str:
    digits = "零一二三四五六七八九"
    if n < 10:
        return digits[n]
    if n < 20:
        return "十" + (digits[n - 10] if n > 10 else "")
    if n < 100:
        tens, ones = divmod(n, 10)
        return digits[tens] + "十" + (digits[ones] if ones else "")
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        result = digits[hundreds] + "百"
        if rest == 0:
            return result
        if rest < 10:
            return result + "零" + digits[rest]
        if rest < 20:
            return result + "一十" + (digits[rest - 10] if rest > 10 else "")
        tens, ones = divmod(rest, 10)
        return result + digits[tens] + "十" + (digits[ones] if ones else "")
    return str(n)


def chapter_html(chapter: dict, total: int, prev=None, nxt=None) -> str:
    n = chapter["number"]
    title = chapter["title"]
    count = chapter["count"]
    attrs = [
        f'data-book="锈墟"',
        'data-toc="index.html"',
        'data-setting="setting.html"',
        f'data-chapter="{n}"',
    ]
    if prev:
        attrs.append(f'data-prev="ch{prev["number"]:02d}.html"')
        attrs.append(f'data-prev-title="{html.escape(prev["title"])}"')
    if nxt:
        attrs.append(f'data-next="ch{nxt["number"]:02d}.html"')
        attrs.append(f'data-next-title="{html.escape(nxt["title"])}"')
    paragraphs = "\n".join(f"<p>{inline_markdown(p)}</p>" for p in chapter["paragraphs"])
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta id="themeColor" name="theme-color" content="#e3f1df">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="https://songdeveloper.github.io/shared/novel-reader.css?v=1">
<script src="https://songdeveloper.github.io/shared/novel-reader.js?v=1" {' '.join(attrs)}></script>
</head>
<body>
<div class="wrap">
<p class="chapno">第 {n} 章 · 共 {total} 章 · 约 {count} 字</p><h1>{html.escape(title)}</h1>{paragraphs}<div class="foot">锈墟 · 三族共存的未来</div>
</div>
</body>
</html>
"""


def update_index(chapters, total_chars: int):
    index_path = ROOT / "index.html"
    text = index_path.read_text(encoding="utf-8")
    items = []
    for ch in chapters:
        items.append(
            f'<li><a href="ch{ch["number"]:02d}.html">'
            f'<span class="n">{ch["number"]:02d}</span>'
            f'<span class="t">{html.escape(ch["title"])}</span>'
            f'<span class="d">{ch["count"]} 字</span></a></li>'
        )
    toc = '<div class="toc"><ol>' + "".join(items) + "</ol></div>"
    text = re.sub(r'<div class="toc"><ol>.*?</ol></div>', toc, text, flags=re.S)
    summary = (
        f'<p class="sub" style="text-align:center;margin-top:26px">'
        f'连载中 · 已发布 {len(chapters)} 章 · 合计约 {total_chars} 字 · '
        f'<a href="原文.md">原文</a></p>'
    )
    text = re.sub(
        r'<p class="sub" style="text-align:center;margin-top:26px">.*?</p>',
        summary,
        text,
        flags=re.S,
    )
    index_path.write_text(text, encoding="utf-8")


def main():
    markdown = SOURCE.read_text(encoding="utf-8")
    chapters = parse_chapters(markdown)
    for i, ch in enumerate(chapters):
        ch["count"] = count_chars("\n".join(ch["paragraphs"]))
    total_chars = sum(ch["count"] for ch in chapters)
    for i, ch in enumerate(chapters):
        prev = chapters[i - 1] if i > 0 else None
        nxt = chapters[i + 1] if i + 1 < len(chapters) else None
        out = ROOT / f'ch{ch["number"]:02d}.html'
        out.write_text(chapter_html(ch, len(chapters), prev, nxt), encoding="utf-8")
    update_index(chapters, total_chars)
    print(f"built {len(chapters)} chapters, {total_chars} chars")


if __name__ == "__main__":
    main()
