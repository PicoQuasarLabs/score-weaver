<h1 align="center">ScoreWeaver</h1>

<p align="center">
  <strong>简体中文</strong> · <a href="README.md" lang="en">English</a>
</p>

<p align="center">
  <strong>多声部扒谱</strong> · Codex Skill · v1.2.0<br>
  把演奏录音或视频整理成分声部的时间轴、MIDI 和可跟练的网页。
</p>

<p align="center">
  <a href="https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml"><img alt="Clean installation" src="https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#把仓库链接发给-codex">安装</a> ·
  <a href="#第一次使用">示例</a> ·
  <a href="#结果怎么看">输出</a> ·
  <a href="#平台与独立部署">平台</a> ·
  <a href="#许可与隐私">许可</a>
</p>

可以指定乐器，也可以让 Codex 自动识别。保留实际演奏时间，便于后续校谱、编曲和教学。

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="六线谱随播放滚动，指板用亮绿色标出当前落指，用青色预告下一音">
  <br>
  <em>这段原创乐句共两小节，速度为 96 BPM。定制的 ScoreWeaver 播放器会随六线谱滚动，在指板上预告下一音。</em>
</p>

## 把仓库链接发给 Codex

在能访问网络和本机终端的 Codex 会话中，发送这一行即可。无需自己下载 ZIP、解压或选择 Python 环境。

```text
请安装并配置 https://github.com/PicoQuasarLabs/score-weaver
```

<details>
<summary>安装细节与升级</summary>

- 安装器使用独立的 Python 3.11 环境，配置 CPU 分轨、乐器识别、MIDI、网址导入与 FFmpeg。模型按 SHA-256 校验。首次下载较大，请预留数 GB 空间。Codex 可能按本机权限设置请求授权。
- 完整环境安装成功时，`core`、`split` 和 `url` 都是 `true`。完整预下载还会返回 `models_checked: true`。在下一轮输入 `$score-weaver`，若技能列表未刷新可新开会话。
- 已装旧版时，向 Codex 说明需要升级。安装器备份已识别的旧版本，再替换技能。重复安装相同版本会复用已有副本。
- 下载模型或访问视频平台需要对应的网络和权限。

**给 Codex 的安装入口** · 读取 [AGENTS.md](AGENTS.md)，获取本仓库，在根目录运行 `python -B install.py --models`，核对返回的技能路径和三项能力。只复制 `score-weaver/` 时，继续执行该目录的 `scripts/bootstrap.py --models`。不要把安装流程交给用户手动完成。

</details>

## 第一次使用

安装完成后，在下一轮附上一段有权处理的录音，试试下面的请求。首次使用建议从 10 至 30 秒开始。

也可以把可访问的单个作品网址写进请求。

**自动识别**

```text
$score-weaver 自动识别这段演奏，给每个声部生成 JSON、MIDI 和同步播放器。
```

**指定声部**

```text
$score-weaver 只提取贝斯，按四弦标准调弦标出建议弦品，标记待复核位置。
```

**指定并补充**

```text
$score-weaver 保留主音吉他，再自动补充其他乐器。把无法区分的声部单独列出。
```

## 结果怎么看

| 文件 | 用途 |
| --- | --- |
| `ensemble.json` | 声部索引、时长、处理状态 |
| `<声部>/part.json` | 乐器、来源和事件数量 |
| `<声部>/score.json` | 带起始秒数和时值的事件，可交给其他工具校订 |
| `<声部>/preview.mid` | 有可用事件时生成的 MIDI 预览 |
| `index.html` | 按需生成的本地播放器，支持变速、定位、A/B 循环和筛选谱面 |

> [!NOTE]
> 自动结果是初稿。识别出乐器不保证能分离它。两把吉他混在一起时可能无法分开，鼓声按频带估计，弦品属于建议。筛选谱面不会改变原声混音。详见[声部与记谱约定](score-weaver/references/parts.md)。

## 平台与独立部署

| 平台 | 自动配置 | 音频输入 |
| --- | --- | --- |
| Windows x64 | Python 3.11、FFmpeg、CPU 分轨 | 混音、独奏或已有分轨 |
| macOS 14+ · Apple Silicon | 使用原生 arm64 Python 和 CPU 分轨 | 混音、独奏或已有分轨 |

仅支持 M 系列 Mac，使用原生 arm64 终端。缺少 FFmpeg 时，Codex 可在获得授权后加上 `--allow-brew`，调用已有的 Homebrew 安装原生 FFmpeg。不会自动安装 Homebrew。

代码复制和环境配置可以单独执行。已有技能时，在技能目录运行 `python3 -B scripts/bootstrap.py --models` 即可准备环境，Windows 可用 `python`。只部署技能文件时，在仓库根目录运行 `python -B score-weaver/scripts/install_skill.py --target codex`。两种方式都不需要把环境提交到仓库。

<details>
<summary>手动安装、升级与诊断</summary>

在仓库根目录运行以下命令。如果 Windows x64 没有 Python 或 uv，可在 PowerShell 中运行 `& .\install.ps1`，它会下载并核对专用 uv 的哈希。其他情况可用 Python 3.10+ 和 pip，或已有的 uv。安装器不改全局 Python 包、系统 PATH 或 Codex 权限。

```sh
python -B install.py --models
python -B install.py --check
```

- 只安装依赖并推迟模型下载可省略 `--models`。模型文件与媒体不在仓库中。
- 仅有 uv 时用 `uv run --no-project --python 3.11 python -B install.py --models`。
- 旧版升级使用 `python -B install.py --models --upgrade`。限制到特定项目可加 `--project <目录>`，与用户级安装二选一。
- [技能目录与回退](score-weaver/references/hosts.md) · [运行环境和命令](score-weaver/references/commands.md) · [备用安装包](https://github.com/PicoQuasarLabs/score-weaver/releases/latest)

</details>

## 验证

从仓库根目录使用安装器返回的 Python 运行以下检查。最后一项用程序生成六秒音频和本机 HTTP 服务，需要提前下载模型。不会上传测试素材。

```sh
python -B tests/setup_test.py
python -B tests/regress.py score-weaver
python -B tests/smoke.py score-weaver
```

v1.2.0 在 Windows x64 上通过 12 项安装测试和 27 项回归测试。端到端检查覆盖 URL 导入、模型推理、分轨、MIDI 及播放器生成，未测量逐音准确率。

## 许可与隐私

ScoreWeaver 自有代码与文档采用 [MIT License](LICENSE)，版权署名 PicoQuasar。分发副本或实质性部分时请保留版权及许可声明。

仅处理有权使用的素材。网址获取受网站访问权限及提取器支持限制。音频分析脚本在本机运行，获取媒体和下载模型需要联网。分享前检查生成目录中的音视频、文件名和来源信息。

自动识别使用的 Discogs-EffNet 和 MTG Jamendo Instrument 模型由 MTG 提供。根据 [MTG 模型许可说明](https://essentia.upf.edu/models.html)，其模型采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，商业用途请向权利人咨询授权。代码许可不覆盖模型权重。

本项目不附带演出素材、模型权重或第三方运行环境。第三方软件和权重分别适用其自身许可，使用前请核对 [Essentia 模型](https://essentia.upf.edu/models.html)、[Basic Pitch](https://github.com/spotify/basic-pitch)、[Demucs](https://github.com/facebookresearch/demucs) 和 [yt-dlp](https://github.com/yt-dlp/yt-dlp) 的条款。

---

PicoQuasar Labs · 作者 PicoQuasar
