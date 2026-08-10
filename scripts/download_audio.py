#!/usr/bin/env python3
"""下载视频音频为 m4a。

支持 YouTube / B站 / 抖音（均经 yt-dlp）。
抖音反爬较强时，可改用 SKILL.md 中的「解析短链 → 搜 B站镜像 → B站 API」降级路径。

用法:
    python scripts/download_audio.py "<视频URL>" -o tmp/audio.m4a
    python scripts/download_audio.py "<URL>" --proxy http://127.0.0.1:7890
"""
import argparse
import os
import shutil
import subprocess
import sys


def find_yt_dlp() -> list:
    """返回可用的 yt-dlp 命令（优先系统二进制，回退到 python -m yt_dlp）。"""
    bin_path = shutil.which("yt-dlp")
    if bin_path:
        return [bin_path]
    return [sys.executable, "-m", "yt_dlp"]


def download(url: str, out_path: str, proxy: str, cookies: str) -> None:
    cmd = find_yt_dlp()
    if proxy:
        cmd += ["--proxy", proxy]
    if cookies:
        cmd += ["--cookies-from-browser", cookies]
    cmd += [
        "-x", "--audio-format", "m4a", "--audio-quality", "0",
        "-o", out_path, url, "--no-playlist", "--no-cache-dir",
    ]
    # yt-dlp 检测到已存在文件会跳过下载，导致转写错误视频，必须先删除
    if os.path.exists(out_path):
        os.remove(out_path)
    subprocess.run(cmd, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="下载视频音频 (YouTube/B站/抖音)")
    ap.add_argument("url", help="视频链接")
    ap.add_argument("-o", "--output", default="tmp/audio.m4a")
    ap.add_argument("--proxy", default=os.getenv("VIDEO_PROXY", ""),
                    help="HTTP 代理，默认读环境变量 VIDEO_PROXY")
    ap.add_argument("--cookies", default="chrome",
                    help="用于 cookies 的浏览器名，留空则禁用 (如 --cookies '')")
    args = ap.parse_args()

    cookies = args.cookies or None
    download(args.url, args.output, args.proxy, cookies)
    print(f"✓ 音频已保存: {args.output}")


if __name__ == "__main__":
    main()
