#!/usr/bin/env python3
"""
幕布 HTML 批量转换 → Obsidian Markdown
用法：
    python3 batch_convert.py <输入目录> <输出目录>
示例：
    python3 batch_convert.py ~/Downloads/幕布导出 ~/Documents/MyVault/读研

功能：
- 递归遍历输入目录下所有 .html 文件
- 每个 HTML → 同路径的 .md 文件
- 图片下载到同级 attachment/图片/ 目录
- 图片按「MMDD_序号.jpg」命名（含年份时为「YYYYMMDD_序号.jpg」）
- 保留完整目录层级
"""

import os
import re
import sys
import urllib.request
import urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup

# ─────────────────────────────────────────────
# 参数处理
# ─────────────────────────────────────────────
if len(sys.argv) < 3:
    print("用法：python3 batch_convert.py <输入目录> <输出目录>")
    sys.exit(1)

INPUT_ROOT  = Path(sys.argv[1]).expanduser().resolve()
OUTPUT_ROOT = Path(sys.argv[2]).expanduser().resolve()

if not INPUT_ROOT.exists():
    print(f"错误：输入目录不存在 → {INPUT_ROOT}")
    sys.exit(1)

# ─────────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────────
def parse_date_key(text, year_hint=""):
    """
    从文本中提取日期 key。
    优先从文本本身提取年份；没有则用 year_hint（父节点年份）。
    返回 'YYYYMMDD' 或 'MMDD'（无年份时）。
    """
    text = text.strip()
    # 带年份：「2023年1月2日」或「2022年8月11日」
    m = re.search(r'(\d{4})年(\d+)月(\d+)日', text)
    if m:
        return f"{m.group(1)}{int(m.group(2)):02d}{int(m.group(3)):02d}"
    # 只有月日：「6月2日」
    m = re.search(r'(\d+)月(\d+)日', text)
    if m:
        if year_hint:
            ym = re.match(r'(\d{4})', year_hint)
            year = ym.group(1) if ym else ""
        else:
            year = ""
        return f"{year}{int(m.group(1)):02d}{int(m.group(2)):02d}"
    return ""


def download_img(url, local_path):
    """下载图片到 local_path，返回是否成功。"""
    if local_path.exists():
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            local_path.write_bytes(r.read())
        return True
    except Exception as e:
        print(f"    ✗ 下载失败 {local_path.name}: {e}")
        return False


# ─────────────────────────────────────────────
# 单文件转换
# ─────────────────────────────────────────────
def convert_html(html_path: Path, out_md: Path, img_dir: Path):
    img_dir.mkdir(parents=True, exist_ok=True)

    with open(html_path, encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    # 状态
    img_cache = {}          # url → fname
    date_counter = {}       # date_key → int
    state = {"date_key": "", "year": ""}

    def get_next_img_fname(date_key):
        date_counter[date_key] = date_counter.get(date_key, 0) + 1
        seq = date_counter[date_key]
        return f"{date_key}_{seq:03d}.jpg" if date_key else f"img_{seq:03d}.jpg"

    def get_text(li):
        content = li.find("div", class_="mm-editor", recursive=False)
        if not content:
            content = li.find("div", class_="content", recursive=False)
        if not content:
            return ""
        for img in content.find_all("img"):
            img.decompose()
        return content.get_text(" ", strip=True)

    def get_image_urls(li):
        urls = []
        for img_li in li.find_all("li", class_="image-item"):
            img_tag = img_li.find("img")
            if img_tag and img_tag.get("src") and not img_tag["src"].startswith("data:"):
                urls.append(img_tag["src"])
        return urls

    def get_children_ul(li):
        div = li.find("div", class_="children", recursive=False)
        return div.find("ul", class_="node-list", recursive=False) if div else None

    def resolve_img(url):
        if url in img_cache:
            return img_cache[url]
        fname = get_next_img_fname(state["date_key"])
        local = img_dir / fname
        ok = download_img(url, local)
        result = fname if ok else None
        img_cache[url] = result
        return result

    raw_lines = []

    def emit(text, depth, img_urls=None):
        if text:
            if depth == 0:
                raw_lines.append(f"## {text}")
            elif depth == 1:
                raw_lines.append(f"### {text}")
            elif depth == 2:
                raw_lines.append(f"#### {text}")
            else:
                indent = "  " * (depth - 3)
                raw_lines.append(f"{indent}- {text}")
        if img_urls:
            indent = ("  " * (depth - 3)) if depth >= 3 else ""
            for url in img_urls:
                fname = resolve_img(url)
                ref = f"![[attachment/图片/{fname}]]" if fname else f"![图片]({url})"
                raw_lines.append(f"{indent}{ref}")

    def walk_li(li, depth, year_hint=""):
        text = get_text(li)

        # 更新日期 key（depth==0 时是顶层节点，可能是年份或日期）
        dk = parse_date_key(text, year_hint)
        if dk:
            state["date_key"] = dk
            if dk not in date_counter:
                date_counter[dk] = 0

        # 检测年份节点（如「2023年」）
        ym = re.match(r'^(\d{4})年$', text.strip())
        if ym:
            state["year"] = text.strip()

        img_urls = get_image_urls(li)
        emit(text, depth, img_urls if img_urls else None)

        child_ul = get_children_ul(li)
        if child_ul:
            for child_li in child_ul.find_all("li", class_="node", recursive=False):
                if child_li.find("ul", class_="image-list"):
                    continue
                walk_li(child_li, depth + 1, state.get("year", ""))

    # 标题
    title_tag = soup.find("title")
    title = title_tag.get_text().strip() if title_tag else html_path.stem
    raw_lines.append(f"# {title}")

    root_ul = soup.body.find("ul") if soup.body else soup.find("ul")
    if root_ul:
        for li in root_ul.find_all("li", class_="node", recursive=False):
            walk_li(li, 0)

    # 空行整理
    final_lines = []
    prev_blank = False
    for line in raw_lines:
        is_heading = line.startswith("#")
        is_blank   = (line == "")
        if is_heading:
            if final_lines and not prev_blank:
                final_lines.append("")
            final_lines.append(line)
            prev_blank = False
        elif is_blank:
            if not prev_blank and final_lines:
                final_lines.append("")
            prev_blank = True
        else:
            final_lines.append(line)
            prev_blank = False
    while final_lines and final_lines[-1] == "":
        final_lines.pop()

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(final_lines) + "\n", encoding="utf-8")

    ok_count = len([v for v in img_cache.values() if v])
    fail_count = len([v for v in img_cache.values() if v is None])
    return ok_count, fail_count


# ─────────────────────────────────────────────
# 批量入口
# ─────────────────────────────────────────────
html_files = sorted(INPUT_ROOT.rglob("*.html"))

if not html_files:
    print(f"未找到任何 .html 文件：{INPUT_ROOT}")
    sys.exit(0)

print(f"共找到 {len(html_files)} 个 HTML 文件，开始处理...\n")

total_ok   = 0
total_fail = 0

for i, html_path in enumerate(html_files, 1):
    # 计算相对路径，映射到输出目录
    rel      = html_path.relative_to(INPUT_ROOT)
    out_md   = OUTPUT_ROOT / rel.with_suffix(".md")
    img_dir  = out_md.parent / "attachment" / "图片"

    print(f"[{i}/{len(html_files)}] {rel}")
    ok, fail = convert_html(html_path, out_md, img_dir)
    print(f"    → 图片 {ok} 张 ✓  {fail} 张 ✗")
    total_ok   += ok
    total_fail += fail

print(f"\n{'='*50}")
print(f"✅ 全部完成！共处理 {len(html_files)} 个文件")
print(f"   图片下载成功：{total_ok} 张  |  失败：{total_fail} 张")
print(f"   输出目录：{OUTPUT_ROOT}")
