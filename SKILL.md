---
name: video-transcribe-skill
description: |
  提取抖音/B站/YouTube视频的完整字幕文案和核心观点，生成 Word 文档。
  当用户提供抖音短链接/B站链接/YouTube链接并要求获取字幕、逐字稿、文案、核心内容时触发。
  支持中文视频，通过多级降级策略（B站字幕 → 音频下载 + Whisper语音识别）确保成功获取。
  生成「核心观点 + 完整字幕（按内容逻辑分段）」格式的 Word（.docx），自动用 present_files 交付。
  触发词：抖音字幕、视频文案、视频逐字稿、提取字幕、douyin transcript、B站字幕、YouTube字幕。
agent_created: true
---

# Video Transcribe — 抖音/B站/YouTube 视频字幕提取

## 概述

从抖音、B站或 YouTube 视频中提取完整字幕文案，并生成「核心观点 + 完整字幕（按内容逻辑分段）」格式的 **Word 文档（.docx）**。核心降级链：B站字幕 → 音频下载 + Whisper 语音识别。

本 Skill 只负责「下载 → 转写 → 整理 → 生成 Word」这条主线，不绑定任何私有知识库或云同步服务。所有路径、代理、模型均可通过环境变量或命令行参数配置，详见 `.env.example` 与 `README.md`。

## 配套脚本

仓库 `scripts/` 下提供三个可独立运行的脚本，AI 既可按下方工作流手动执行命令，也可直接调用脚本：

| 脚本 | 作用 |
|------|------|
| `scripts/download_audio.py` | 统一下载音频：YouTube（yt-dlp）、B站（API）、抖音（解析短链并搜索 B站镜像） |
| `scripts/transcribe.py` | Whisper 转写 + `zhconv` 繁转简 + 规则式标点恢复，输出 `transcript.json` |
| `scripts/build_docx.py` | 读取 `transcript.json`，按内容逻辑分段，生成带核心观点的 Word 文档 |

典型一键流程：

```bash
python scripts/download_audio.py "<视频URL>" -o tmp/audio.m4a
python scripts/transcribe.py tmp/audio.m4a -o transcript.json
python scripts/build_docx.py transcript.json -o "output/<一句话标题>.docx" --title "<一句话标题>"
```

## 输出格式（必须遵守）

### 语言要求（强制）

1. **必须使用简体中文** — Whisper 转写可能输出繁体中文（尤其是港台 YouTube 视频），必须用 `zhconv` 转换为简体中文后再写入 Word。所有文字（标题、核心观点、字幕正文）一律简体。
2. **必须保留标点符号** — Whisper 中文输出不含标点符号，必须进行标点恢复后再保存。实践表明规则式方案（先合并相邻短片段为完整句子，再按语义加标点）在中文口语内容上比 HuggingFace 标点模型更稳定——后者常在非疑问句末尾产生过多 `？`。因此默认走规则式，HF 模型仅作为可选路径。

### 文件命名

**必须用简体中文一句话概括核心内容作为文件名**，不使用简单的英文/拼音/日期命名。

- ❌ 错误：`transcript.docx`、`douyin_video.docx`、`worldcup_didi.docx`
- ✅ 正确：`滴滴出海拉美-如何在Uber后院用三大招抢下一半市场.docx`
- 格式：`<核心主题>-<一句话概括内容>.docx`
- 使用 `-` 或 `—` 连接主题和概括，避免过长的纯连字符标题

### 文件内容结构

```
【文档标题】（Heading 0 / Title 样式）— 中文一句话核心内容
【视频基本信息】（正文段落）— 标题、作者、时长、平台、链接
【核心观点】（Heading 1 标题 + 正文）— 200-400字摘要，3-5个要点
──────（分隔线）──────
【完整字幕】（Heading 1 标题 + 正文段落）— 按内容逻辑分段，每段标注起始时间戳
```

核心观点必须放在字幕**前面**，用分隔线区分。先让读者快速了解内容，再提供逐字稿。

### 字幕分段规则（重要）

**字幕保存采用「按内容逻辑分段」模式，而非逐句保存。** 分析字幕内容的内在逻辑关系，将表达完整意思的连续句子组织成段落。

#### 分段原则

1. **语义完整性优先** — 一个段落应表达一个完整的意思或论点。话题转换、场景切换、论点变化时开启新段落。
2. **段落长度适中** — 每段通常 3-8 句话（约 100-300 字）。过短（1-2 句）合并到相邻段落；过长（>400 字）在语义转折处拆分。
3. **时间戳标注段落起始** — 每段开头标注该段第一句话的时间戳（加粗灰色），段内后续句子不再单独标注。
4. **保留所有内容** — 分段不删减任何文字，只是组织方式改变。每句话原文必须完整保留。
5. **段落间空行分隔** — 段落之间留空行，增强可读性。

#### 分段判断依据

- **话题转换**：从 A 话题转向 B 话题时分段
- **场景/视角切换**：叙述视角、时间线、空间位置变化时分段
- **论点递进**：同一话题下论点明显递进时可分段，也可保持一段（视长度）
- **情绪/语气转折**：语气明显变化时分段
- **列举完毕**：连续列举结束后回到总结或新话题时分段

#### 分段示例

**❌ 逐句保存（不推荐）**：
```
[00:15] 今天我想和大家聊聊一个话题。
[00:18] 就是关于消费和创造的关系。
[00:22] 很多人觉得消费能带来快乐。
```

**✅ 按内容逻辑分段**：
```
[00:15] 今天我想和大家聊聊一个话题，就是关于消费和创造的关系。很多人觉得消费能带来快乐，但实际上，消费的快乐是短暂的。真正持久的快乐来自于创造。

[01:05] 为什么这么说呢？因为消费本质上是在消耗已有的东西，而创造是在产生新的东西。
```

## 工作流

### 阶段 1：定位视频源

**目标**：根据链接类型确定处理路径。

**链接类型判断**：
- `youtube.com/watch?v=` 或 `youtu.be/` → **YouTube 路径**
- `bilibili.com/video/BV` → **B站直接路径**
- `douyin.com` 或短链接 → **抖音路径**（解析短链 → 搜 B站镜像）

1. **解析抖音短链接** — 用 `curl -sI -L` 跟踪重定向，提取 `video_id`。
2. **搜索 B站 同步版** — 用视频标题关键词搜索 B站（抖音热门视频常被搬运到 B站，B站 API 更开放）。
3. **获取 B站 视频信息** — 调用 B站 API 取标题、作者、时长、CID，并检查是否有内置字幕。

### 阶段 2：获取文字内容

#### 路径 A：B站有内置字幕（优先）

调用 `https://api.bilibili.com/x/player/v2?bvid=<BV>&cid=<CID>`，从 `data.subtitle.subtitles` 取 `subtitle_url` 下载 JSON 字幕，解析 `body[].content`。

#### 路径 B：无字幕 → 音频 + Whisper

1. **获取音频流 URL**（`https://api.bilibili.com/x/player/playurl?bvid=<BV>&cid=<CID>&fnval=4048&fourk=1`），从 `data.dash.audio[0].baseUrl` 取地址。
2. **下载音频**（带 UA 与 Referer）。
3. **Whisper 语音识别**：`whisper.load_model("small").transcribe(audio, language="zh")`。

#### 路径 C：YouTube → yt-dlp 音频下载 + Whisper

1. **获取元数据**：`yt-dlp --dump-json "<URL>"` 取标题/作者/时长。
2. **下载音频**（需代理 + Chrome cookies）：

   > **注意**：
   > - 下载前必须删除旧音频文件，否则 yt-dlp 会复用上一次文件导致转写错误视频。
   > - YouTube 需要 cookies 认证，从 Chrome 浏览器获取（`--cookies-from-browser chrome`）。
   > - 代理为**可选项**，通过环境变量 `VIDEO_PROXY` 传入（如 `http://127.0.0.1:7890`），留空则不使用代理。
   > - youtube-transcript-api 常被 YouTube IP 封锁，不推荐依赖。

3. **Whisper 语音识别** — 同路径 B。

### 阶段 3：整理输出

1. **繁体转简体（强制）**：

   ```python
   from zhconv import convert
   text = convert(text, 'zh-cn')
   ```

2. **修正 Whisper 的常见识别错误**：专有名词（公司名、人名）按上下文修正；同音字混淆按语义判断。

3. **标点符号恢复（强制）**：

   Whisper 中文输出不含标点。默认采用**规则式**方案：先合并相邻短片段（时间间隔 < 2.5s）为完整句子，再按语义加标点（`吗/呢/吧` → `？`，`啊/哇/呀/啦` → `！`，连接词前加 `，`，句末补 `。`）。`scripts/transcribe.py` 已实现该逻辑，可直接调用。

4. **按内容逻辑分段** — 分析逐句 segments 的语义关系，将表达完整意思的连续句子合并为段落。遍历所有 segments，根据话题转换、论点递进、场景切换等信号决定分段点；段落起始时间戳取第一句的 start 时间；确保不遗漏任何句子。

5. **提炼核心观点** — 从字幕内容提炼 3-5 个要点（200-400 字摘要），置于字幕前方。

6. **生成 Word 文档（.docx）** — 使用 `python-docx`，保存到 `output/<中文一句话标题>.docx`：

   ```python
   from docx import Document
   from docx.shared import Pt, RGBColor
   from docx.enum.text import WD_ALIGN_PARAGRAPH

   doc = Document()
   title = doc.add_heading('<中文一句话核心内容标题>', level=0)
   title.alignment = WD_ALIGN_PARAGRAPH.CENTER

   doc.add_heading('视频基本信息', level=1)
   for line in [f"标题：{video_title}", f"作者：{author}", f"时长：{duration}", f"平台：{platform}", f"链接：{url}"]:
       doc.add_paragraph(line)

   doc.add_heading('核心观点', level=1)
   for point in key_points:
       doc.add_paragraph(point, style='List Bullet')

   doc.add_paragraph('─' * 30)

   doc.add_heading('完整字幕', level=1)
   for ts, text in transcript_paragraphs:  # [(timestamp, text), ...]
       p = doc.add_paragraph()
       run = p.add_run(f"[{ts}] ")
       run.bold = True
       run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
       p.add_run(text)
       doc.add_paragraph()
   doc.save('output/<中文一句话标题>.docx')
   ```

   **格式要点**：标题 `level=0` 居中；核心观点 `List Bullet`；字幕按逻辑分段，段首时间戳加粗灰色；段落间空行。

7. **用 present_files 交付**。

## 依赖

- **Python 库**：`openai-whisper`（`pip install openai-whisper`）、`python-docx`、`zhconv`（繁转简）、`requests`（B站 API）
- **标点恢复**：规则式（无额外依赖，默认）；可选 HuggingFace 模型 `p208p2002/zh-wiki-punctuation-restore`（`pip install transformers torch`）
- **yt-dlp**：`pip install yt-dlp`，用于 YouTube 音频下载
- **Whisper 模型**：`small`（平衡速度与精度，首次自动下载约 2GB）；Apple Silicon 可改用 `mlx-whisper` 获得 GPU 加速
- **B站 API**：无需认证，公开接口
- **代理**（可选）：环境变量 `VIDEO_PROXY`，访问 YouTube 时通常需要

## 常见问题

| 问题 | 解决方案 |
|------|---------|
| B站 无同步版 | 扩大搜索范围（用核心关键词而非完整标题），或尝试西瓜视频、微博视频 |
| YouTube 提示 "Sign in to confirm you're not a bot" | 使用 `--cookies-from-browser chrome` 从 Chrome 获取 cookies |
| yt-dlp 复用旧音频文件 | 检测到旧文件会跳过下载，导致转写错误视频。下载前先删除旧文件，或使用 `--no-cache-dir` |
| Safari cookies 权限被拒 | macOS 限制，改用 Chrome cookies |
| youtube-transcript-api 被 IP 封锁 | 不推荐使用，直接走 yt-dlp + Whisper |
| 音频下载失败 | B站 音频 URL 有时效性（约 2 小时），需重新调用 playurl API |
| Whisper 识别质量差 | 换用 `medium` 模型（更慢更准），或手动检查修正 |
| 抖音 API 反爬 | 不依赖抖音 API，始终走 B站 同步版路径 |
| Whisper 输出繁体中文 | `from zhconv import convert; text = convert(text, 'zh-cn')` |
| 字幕没有标点符号 | Whisper 中文输出不含标点，默认规则式恢复（先合并片段再加标点） |
| 标点模型产生过多问号 | HF 模型在口语内容上易产生过多 `？`，建议用规则式方案 |
