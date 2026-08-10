#!/usr/bin/env python3
"""读取 transcript.json，按内容逻辑分段，生成 Word 文档。

核心观点可用 --key-points 传入；不传则留空，建议由 AI 在生成前从字幕提炼。

用法:
    python scripts/build_docx.py transcript.json -o "output/一句话标题.docx" --title "一句话标题"
    python scripts/build_docx.py transcript.json -o out.docx --title T \
        --info "标题：xxx" "作者：yyy" "时长：10:30" "平台：YouTube" "链接：url" \
        --key-points "观点1" "观点2"
"""
import argparse
import json
import re
from docx import Document
from docx.shared import RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


def fmt_ts(sec: float) -> str:
    m = int(sec // 60)
    s = int(sec % 60)
    return f"{m:02d}:{s:02d}"


def segment_for_docx(merged: list, max_sent: int = 8) -> list:
    """启发式分段：按句数累积切段（语义级分段建议由 AI 最终调整）。"""
    paras = []
    cur_start = None
    cur_text = ""
    count = 0
    for m in merged:
        sent_count = len(re.findall(r"[。！？]", m["text"])) + 1
        if cur_start is None:
            cur_start = m["start"]
            cur_text = m["text"]
            count = sent_count
        elif count + sent_count > max_sent:
            paras.append((cur_start, cur_text))
            cur_start = m["start"]
            cur_text = m["text"]
            count = sent_count
        else:
            cur_text += m["text"]
            count += sent_count
    if cur_start is not None:
        paras.append((cur_start, cur_text))
    return paras


def build(merged: list, out_path: str, title: str, info: list, key_points: list) -> None:
    doc = Document()

    t = doc.add_heading(title or "视频字幕", level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if info:
        doc.add_heading("视频基本信息", level=1)
        for line in info:
            doc.add_paragraph(line)

    if key_points:
        doc.add_heading("核心观点", level=1)
        for kp in key_points:
            doc.add_paragraph(kp, style="List Bullet")

    doc.add_paragraph("─" * 30)

    doc.add_heading("完整字幕", level=1)
    for ts, text in segment_for_docx(merged):
        p = doc.add_paragraph()
        r = p.add_run(f"[{fmt_ts(ts)}] ")
        r.bold = True
        r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
        p.add_run(text)
        doc.add_paragraph()

    doc.save(out_path)


def main() -> None:
    ap = argparse.ArgumentParser(description="生成字幕 Word 文档")
    ap.add_argument("transcript", help="transcript.json 路径")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--info", nargs="*", default=[], help="视频基本信息行")
    ap.add_argument("--key-points", nargs="*", default=[], help="核心观点列表")
    args = ap.parse_args()

    with open(args.transcript, encoding="utf-8") as f:
        merged = json.load(f)

    build(merged, args.output, args.title, args.info, args.key_points)
    print(f"✓ Word 已保存: {args.output}")


if __name__ == "__main__":
    main()
