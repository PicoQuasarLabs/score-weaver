# ScoreWeaver · 多声部扒谱

PicoQuasar Labs · 作者 PicoQuasar

**Codex Skill · v1.1.1**　把演奏录音或视频整理成分声部的时间轴、MIDI 和可跟练的网页。可以指定乐器，也可以让 Codex 自动识别。保留实际演奏时间，便于后续校谱、编曲和教学。

ScoreWeaver is a Codex skill for drafting time-aligned scores from performances. Pick a part, detect instruments, or combine both. See [installation](score-weaver/references/hosts.md) and [runtime setup](score-weaver/references/commands.md).

## 先试这三个例子

在 Codex 里附上有权处理的音视频，或把可访问的单个作品网址放在请求中。

```text
$score-weaver 自动识别这段演奏，给每个声部生成 JSON、MIDI 和同步播放器。
$score-weaver 只提取贝斯，按四弦标准调弦标出建议弦品，标记待复核位置。
$score-weaver 保留主音吉他，再自动补充其他乐器。把无法区分的声部单独列出。
```

## 安装到 Codex

1. 下载并解压项目，进入能看到 `score-weaver/SKILL.md` 的项目根目录。若只下载了技能 ZIP，从解压后的 `score-weaver` **上一级**执行。
2. 准备 Python 3.11 和 FFmpeg，确认终端能运行 `python`、`ffmpeg` 和 `ffprobe`。macOS 或 Linux 可将下文的 `python` 换成 `python3.11`。
3. 先预览目标目录，再执行安装。已安装旧版本请看[升级和回退](score-weaver/references/hosts.md)。

```sh
python score-weaver/scripts/install_skill.py --target codex --dry-run
python score-weaver/scripts/install_skill.py --target codex
```

4. 新开 Codex 会话，输入以下请求。安装脚本只复制技能，音频处理环境需要另外配置。

```text
$score-weaver 请按 references/commands.md 检查本机环境，在独立的 Python 3.11 环境配置本地扒谱、CPU 分轨和网址导入。不要覆盖已有环境。运行 doctor.py --require core,split,url --deep --json 并报告结果。
```

手动配置见[依赖与命令](score-weaver/references/commands.md)。首次运行可能下载较大的模型，CPU 处理整曲需要时间。建议先试 10 至 30 秒片段。已有独立乐器音轨时可跳过混音分离。

## 结果怎么看

| 文件 | 用途 |
| --- | --- |
| `ensemble.json` | 声部索引、时长、处理状态 |
| `<声部>/part.json` | 乐器、来源和事件数量 |
| `<声部>/score.json` | 带起始秒数和时值的事件，可交给其他工具校订 |
| `<声部>/preview.mid` | 有可用事件时生成的 MIDI 预览 |
| `index.html` | 按需生成的本地播放器，支持变速、定位、A/B 循环和筛选谱面 |

自动结果是初稿。识别出乐器不保证能分离它。两把吉他混在一起时可能无法分开，鼓声按频带估计，弦品属于建议。筛选谱面不会改变原声混音。详见[声部与记谱约定](score-weaver/references/parts.md)。

## 许可与隐私

ScoreWeaver 自有代码与文档采用 [MIT License](LICENSE)，版权署名 PicoQuasar。分发副本或实质性部分时请保留版权及许可声明。

仅处理有权使用的素材。网址获取受网站访问权限及提取器支持限制。音频分析脚本在本机运行，获取媒体和下载模型需要联网。分享前检查生成目录中的音视频、文件名和来源信息。

自动识别使用的 Discogs-EffNet 和 MTG Jamendo Instrument 模型由 MTG 提供。根据 [MTG 模型许可说明](https://essentia.upf.edu/models.html)，其模型采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，商业用途请向权利人咨询授权。代码许可不覆盖模型权重。

本项目不附带演出素材、模型权重或第三方运行环境。第三方软件和权重分别适用其自身许可，使用前请核对 [Essentia 模型](https://essentia.upf.edu/models.html)、[Basic Pitch](https://github.com/spotify/basic-pitch)、[Demucs](https://github.com/facebookresearch/demucs) 和 [yt-dlp](https://github.com/yt-dlp/yt-dlp) 的条款。

## 验证

在装好核心依赖的环境中，从源码项目根目录执行 `python -B tests/regress.py score-weaver`。本版在 Windows、Python 3.11 和 CPU 环境通过 27 项回归测试，并使用约 7 分 39 秒的演奏验证分轨和同步播放。未测量逐音准确率。
