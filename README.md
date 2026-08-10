# video-transcribe-skill

从抖音 / B站 / YouTube 视频提取完整字幕，生成「核心观点 + 按内容逻辑分段的完整字幕」Word 文档。

核心流水线：**下载音频 → Whisper 转写 → 繁转简 → 标点恢复 → 按内容逻辑分段 → 生成 .docx**。

不绑定任何私有云服务或知识库，所有路径、代理、模型均可配置，可直接作为命令行工具使用，也可作为 AI Agent 的 Skill 加载。

## 功能特性

- 三平台覆盖：YouTube（yt-dlp）、B站（API + 字幕）、抖音（yt-dlp / B站镜像降级）
- 强制简体中文：自动 `zhconv` 繁转简，兼容港台视频
- 标点恢复：规则式方案在中文口语上比标点模型更稳定
- 逻辑分段：按语义而非逐句保存，每段标注起始时间戳
- 零云依赖：输出纯本地 `.docx`，可自行同步到任意知识库

## 目录结构

```
video-transcribe-skill/
├── SKILL.md              # Skill 定义（AI Agent 加载用）
├── README.md
├── LICENSE
├── .env.example          # 配置模板
├── requirements.txt
├── scripts/
│   ├── download_audio.py # 下载音频
│   ├── transcribe.py     # 转写 + 繁转简 + 标点恢复
│   └── build_docx.py     # 分段 + 生成 Word
├── tmp/                  # 临时音频（gitignore）
└── output/               # 生成的 docx（gitignore）
```

## 安装

```bash
git clone <your-repo>/video-transcribe-skill.git
cd video-transcribe-skill
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

> Apple Silicon 用户可改用 `mlx-whisper` 获得 GPU 加速：`pip install mlx-whisper`，
> 转写时设置 `WHISPER_MODEL=mlx-community/whisper-large-v3-mlx`（见 `.env.example`）。

## 配置

复制模板并按需填写：

```bash
cp .env.example .env
```

| 变量 | 说明 | 默认 |
|------|------|------|
| `VIDEO_PROXY` | 访问 YouTube 的 HTTP 代理（如 `http://127.0.0.1:7890`），留空不使用 | 空 |
| `WHISPER_MODEL` | Whisper 模型名（`small` / `medium` / mlx 路径） | `small` |
| `OUTPUT_DIR` | 输出目录 | `output` |

脚本同时从命令行参数读取这些变量，命令行优先。

## 用法

### 命令行（端到端）

```bash
# 1. 下载音频
python scripts/download_audio.py "https://www.youtube.com/watch?v=xxxx" -o tmp/audio.m4a

# 2. 转写（繁转简 + 标点恢复）
python scripts/transcribe.py tmp/audio.m4a -o transcript.json

# 3. 生成 Word（核心观点建议从字幕提炼后传入）
python scripts/build_docx.py transcript.json \
  -o "output/一句话标题.docx" --title "一句话标题" \
  --info "标题：xxx" "作者：yyy" "时长：10:30" "平台：YouTube" "链接：<url>" \
  --key-points "观点1" "观点2" "观点3"
```

### 作为 AI Agent Skill

将本目录放入 Agent 的 skills 路径（如 `~/.workbuddy/skills/` 或 `~/.claude/skills/`），
Agent 在收到视频链接并匹配触发词时会按 `SKILL.md` 的流程自动执行。分段与核心观点提炼由 Agent 基于语义完成。

## 已知限制

- Whisper 中文识别存在同音字错误，专有名词建议人工核对
- 抖音直连常触发反爬，优先走 B站镜像（见 SKILL.md 降级路径）
- 规则式分段为启发式，长视频建议人工微调段落边界

## License

MIT — 详见 [LICENSE](LICENSE)
