#!/usr/bin/env python3
"""Whisper 转写 + 繁转简 + 规则式标点恢复 -> transcript.json。

输出格式: [{"start": float, "end": float, "text": str}, ...]
其中 text 已合并相邻短片段并补上标点、转为简体中文。

用法:
    python scripts/transcribe.py tmp/audio.m4a -o transcript.json
    python scripts/transcribe.py tmp/audio.m4a --model medium --device cpu
"""
import argparse
import json
import os
import re

try:
    from zhconv import convert as zhconv_convert
except ImportError:
    zhconv_convert = None


def load_whisper(model_name: str):
    import whisper
    return whisper.load_model(model_name)


def add_punctuation(text: str) -> str:
    """对一段已合并的文本补标点（规则式，针对中文口语）。"""
    text = text.strip()
    if not text:
        return text
    if text[-1] not in "。？！，、":
        if re.search(r"(吗|呢|吧|咋|怎|谁|哪)$", text):
            text += "？"
        elif re.search(r"(啊|哇|呀|啦|咯|呦|哦|耶)$", text):
            text += "！"
        else:
            text += "。"
    # 常见连接词前补逗号（避免句首误加）
    text = re.sub(r"(?<=。)(但是|所以|因为|而且|不过|于是|然后|其实|如果|虽然|可是|并且|同时)",
                  r"，\1", text)
    # 清理重复标点
    text = re.sub(r"[，。]{2,}", lambda m: "，" if "，" in m.group() else "。", text)
    return text


def merge_and_punctuate(segments: list, gap: float = 2.5) -> list:
    """合并时间间隔 < gap 秒的相邻片段为完整句子，再补标点。"""
    merged = []
    buf = None
    prev_end = None
    for s in segments:
        t = s["text"].strip()
        if not t:
            continue
        if buf is None:
            buf = {"start": s["start"], "text": t}
        else:
            if prev_end is not None and (s["start"] - prev_end) < gap:
                buf["text"] += t
            else:
                merged.append(buf)
                buf = {"start": s["start"], "text": t}
        prev_end = s["end"]
    if buf:
        merged.append(buf)
    for m in merged:
        m["text"] = add_punctuation(m["text"])
    return merged


def main() -> None:
    ap = argparse.ArgumentParser(description="Whisper 转写 + 繁转简 + 标点恢复")
    ap.add_argument("audio", help="音频文件路径")
    ap.add_argument("-o", "--output", default="transcript.json")
    ap.add_argument("--model", default=os.getenv("WHISPER_MODEL", "small"))
    ap.add_argument("--language", default="zh")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--gap", type=float, default=2.5, help="合并相邻片段的时间阈值(秒)")
    args = ap.parse_args()

    if zhconv_convert is None:
        print("⚠ 未安装 zhconv，跳过繁转简（pip install zhconv）")

    model = load_whisper(args.model)
    result = model.transcribe(args.audio, language=args.language, fp16=(args.device == "cuda"))

    segs = [{"start": s["start"], "end": s["end"], "text": s["text"]}
            for s in result.get("segments", [])]
    if zhconv_convert:
        for s in segs:
            s["text"] = zhconv_convert(s["text"], "zh-cn")

    merged = merge_and_punctuate(segs, gap=args.gap)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print(f"✓ 转写 {len(segs)} 片段 → {args.output}（合并为 {len(merged)} 段）")


if __name__ == "__main__":
    main()
