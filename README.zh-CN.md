<h1 align="center">ScoreWeaver</h1>

<p align="center">
  <strong>简体中文</strong> · <a href="README.md" lang="en">English</a>
</p>

<p align="center">
  <strong>多声部扒谱</strong> · Codex Skill · v1.4.0<br>
  从演奏录音或视频生成分谱、合奏 MIDI 和同步跟练页。
</p>

<p align="center">
  <a href="https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml"><img alt="Clean installation" src="https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <a href="#把仓库链接发给-codex">安装</a> ·
  <a href="#第一次使用">示例</a> ·
  <a href="#逐音复听">复听</a> ·
  <a href="#结果怎么看">输出</a> ·
  <a href="#平台与独立部署">平台</a> ·
  <a href="#许可与隐私">许可</a>
</p>

指定想听的乐器，或让 Codex 识别多个声部。在复听页选择音符，对照录音试听，再把校订结果用于编曲或教学。

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="六线谱随播放滚动，指板用亮绿色标出当前落指，用青色预告下一音">
  <br>
  <em>这段原创乐句共两小节，速度为 96 BPM。定制的 ScoreWeaver 播放器会随六线谱滚动，在指板上预告下一音。</em>
</p>

**v1.4.0 新增**　[逐弦对照把位和和弦](#逐音复听) · [修订前后校验](score-weaver/references/review.md#prove-what-changed) · [版本说明](https://github.com/PicoQuasarLabs/score-weaver/releases/tag/v1.4.0)

## 把仓库链接发给 Codex

在能访问网络和本机终端的 Codex 会话中，发送这一行即可。无需自己下载 ZIP、解压或选择 Python 环境。

```text
请安装并配置 https://github.com/PicoQuasarLabs/score-weaver
```

已经安装过的用户可以直接要求升级。升级会备份可识别的旧版，复用兼容的本地环境。

```text
请把 https://github.com/PicoQuasarLabs/score-weaver 升级到 v1.4.0，核对安装版本和模型状态。
```

<details>
<summary>安装细节</summary>

- 安装器使用独立的 Python 3.11 环境，配置 CPU 分轨、乐器识别、MIDI、网址导入与 FFmpeg。模型按 SHA-256 校验。首次下载较大，请预留数 GB 空间。Codex 可能按本机权限设置请求授权。
- 完整环境安装成功时，`core`、`split` 和 `url` 都是 `true`。完整预下载还会返回 `models_checked: true`。在下一轮输入 `$score-weaver`，若技能列表未刷新可新开会话。
- 下载模型或访问视频平台需要对应的网络和权限。

**给 Codex 的安装入口** · 读取 [AGENTS.md](AGENTS.md)，获取本仓库，在根目录运行 `python -B install.py --models`，核对返回的技能路径和三项能力。只复制 `score-weaver/` 时，继续执行该目录的 `scripts/bootstrap.py --models`。不要把安装流程交给用户手动完成。

</details>

## 第一次使用

安装完成后，在下一轮附上一段有权处理的录音，试试下面的请求。首次使用建议从 10 至 30 秒开始。

也可以把可访问的单个作品网址写进请求。

**自动识别**

```text
$score-weaver 自动识别乐器，为能分离的声部生成 JSON 和 MIDI，再做一个可以切换声部的同步跟练页。
```

**指定声部**

```text
$score-weaver 只提取贝斯，按四弦标准调弦标出建议弦品，标记待复核位置。
```

**指定并补充**

```text
$score-weaver 保留主音吉他，再自动补充其他乐器。把无法区分的声部单独列出。
```

## 逐音复听

```text
$score-weaver 对照现场视频和分轨复核 TAB。逐次检查重复乐句的结尾有没有整组移位，分别列出等音换位和实际改音的地方。
```

[复核流程](score-weaver/references/review.md)会根据实际调弦一起安排同时发声和延长的音。画面看得清时，可以用左手活动区域缩小弦位范围。工具还会把同一时间出现的频峰与前面的和弦比较，包括原谱标为泛音的片段。复听页支持逐弦对照、试听候选和回听前一次起音。证据不足的位置保留待核，确认后再改谱。

```text
$score-weaver 对照贝斯分轨核对单音，优先列出音高存疑的地方。生成中文复听页和合奏 MIDI，保留已有的现场拍点。
```

1. **确认时间轴。** 如果两份录音来自同一次演出，ScoreWeaver 可以比较多个片段的波形，估计时间差并标记剪辑或漂移。先核对首尾，再导入分轨。
2. **听有疑点的音。** 在复听页选择一个事件，减速循环附近的录音，分别试听谱面音高与分轨估计音高。可以把分轨作为第二条试听音轨。泛音、余响和串音会影响估计，多音另做频谱对照，打击乐保留起音检查。
3. **保存判断。** 标记“保留”“需再听”或“存疑”，写下建议按法，再导出复核记录。清除浏览器数据前请先导出。原始分谱会保持不变。

确认休止段后，可以限定每轨的演奏区间。轻奏被过滤时，可放宽门限或关闭过滤。合奏 MIDI 在拍点完整时跟随现场速度，拍点不完整时按秒保留起音。详见[命令与参数](score-weaver/references/commands.md#verify-and-preview)。

## 结果怎么看

| 文件 | 用途 |
| --- | --- |
| `ensemble.json` | 声部索引、时长、处理状态 |
| `<声部>/part.json` | 乐器、来源和事件数量 |
| `<声部>/score.json` | 带起始秒数和时值的事件，可交给其他工具校订 |
| `<声部>/preview.mid` | 有可用事件时生成的 MIDI 预览 |
| `index.html` | 可选的跟练页，支持变速、段落跳转、A/B 循环、声部筛选和适用声部的指板 |
| `performance.mid` | 可选的合奏或指定声部 MIDI，文件名可自定 |
| `<声部>-review.html` | 可选的逐音复听页，支持本地笔记与导出 |
| `<声部>-review.json` | 事件编号、时间、复核类别及可用的音高证据 |
| `score-review.json` | 从复听页导出的标记、笔记和对应分谱的校验值 |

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
python -B tests/performance_test.py
python -B tests/review_test.py score-weaver
python -B tests/regress.py score-weaver
python -B tests/smoke.py score-weaver
```

[全新环境测试](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml)在 Windows x64 和 Apple 芯片 Mac 上运行。测试包含 12 项安装检查、15 项音频与复核测试、37 项弦位和多音合成测试，以及 27 项回归检查。端到端样例验证本地文件、网址读取、CPU 分轨、MIDI、播放器和复听页。真实演奏的逐音准确度仍需听辨。

## 许可与隐私

复听页可能包含波形、源文件名或音频引用。使用 `--media` 会把录音复制进结果目录。分享前请检查媒体、参考帧、分谱和导出的复听笔记。系统录音可能收录其他应用的声音，开始前应取得明确许可。

ScoreWeaver 自有代码与文档采用 [MIT License](LICENSE)，版权署名 PicoQuasar。分发副本或实质性部分时请保留版权及许可声明。

仅处理有权使用的素材。网址获取受网站访问权限及提取器支持限制。音频分析脚本在本机运行，获取媒体和下载模型需要联网。分享前检查生成目录中的音视频、文件名和来源信息。

自动识别使用的 Discogs-EffNet 和 MTG Jamendo Instrument 模型由 MTG 提供。根据 [MTG 模型许可说明](https://essentia.upf.edu/models.html)，其模型采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，商业用途请向权利人咨询授权。代码许可不覆盖模型权重。

本项目不附带演出素材、模型权重或第三方运行环境。第三方软件和权重分别适用其自身许可，使用前请核对 [Essentia 模型](https://essentia.upf.edu/models.html)、[Basic Pitch](https://github.com/spotify/basic-pitch)、[Demucs](https://github.com/facebookresearch/demucs) 和 [yt-dlp](https://github.com/yt-dlp/yt-dlp) 的条款。

---

PicoQuasar Labs · 作者 PicoQuasar
