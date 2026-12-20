<h1 align="center">ScoreWeaver</h1>

<p align="center"><strong>简体中文</strong> · <a href="README.md" lang="en">English</a></p>

<p align="center">从一段演奏中提取分谱和 MIDI，跟着原声看谱，逐音复听。</p>

| 使用环境 | 源码分支 | 安装与使用 | 调用 |
| --- | --- | --- | --- |
| **Codex** | [`main`](https://github.com/PicoQuasarLabs/score-weaver/tree/main) | [Codex 指南](docs/codex/README.zh-CN.md) · [ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/main.zip) | `$score-weaver` |
| **Claude Code** | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [Claude Code 指南](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md) · [ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/claude-code.zip) | `/score-weaver` |

两个版本独立开发和发布。当前 `main` 分支的安装器只安装 **Codex 版**。使用 Claude Code 请选 [`claude-code` 分支](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code)。

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="六线谱跟随演奏滚动，指板以亮绿色显示当前落指，以青色预告下一音">
  <br>
  <em>两小节原创乐句，96 BPM。播放时可变速、循环，也可以只看一个声部。</em>
</p>

## 安装

在能联网并使用本机终端的会话里，复制对应的一句。首次配置请预留数 GB 空间。支持 Windows x64 和搭载 Apple 芯片的 Mac（macOS 14 及以上）。

### 把仓库链接发给 Codex

```text
请从 https://github.com/PicoQuasarLabs/score-weaver/tree/main 安装并配置 ScoreWeaver 的 Codex 版，核对技能路径和模型状态。
```

### 在 Claude Code 中安装

```text
请从 https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code 安装并配置 ScoreWeaver 的 Claude Code 版，核对技能路径和模型状态。
```

两个版本可以共存，升级时请指定原来的分支。[v1.4.0 发布包](https://github.com/PicoQuasarLabs/score-weaver/releases/tag/v1.4.0) 仅适用于 Codex。

手动安装请下载表格中对应的 ZIP，解压后在含 `install.py` 的目录运行 `python -B install.py --models`。

## 第一次使用

附上一段有权处理的录音，建议先试 10 到 30 秒。

**Codex**

```text
$score-weaver 只提取贝斯，生成 MIDI 和同步跟练页，把音高存疑的位置标出来。
```

**Claude Code**

```text
/score-weaver 只提取贝斯，生成 MIDI 和同步跟练页，把音高存疑的位置标出来。
```

也可以让它自动识别乐器，或指定主音吉他后补充其他声部。

## 逐音复听

在复听页循环一小段录音，对照原声、分轨和谱面音高，检查和弦与弦位。自动转录是初稿，同一轨里的两把吉他可能无法分开。查看[复核示例](docs/codex/README.zh-CN.md#逐音复听)和[输出文件](docs/codex/README.zh-CN.md#结果怎么看)。

## 许可与隐私

分析在本机运行。分享前请检查音频、文件名、视频帧和复听笔记。代码与文档采用 [MIT](LICENSE)，模型和第三方依赖另有许可，详见[使用限制](docs/codex/README.zh-CN.md#许可与隐私)。

[安装与排错](docs/codex/README.zh-CN.md#平台与独立部署) · [分支与贡献指南](CONTRIBUTING.zh-CN.md) · [查看本分支测试](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml?query=branch%3Amain)

PicoQuasar Labs · 作者 PicoQuasar
