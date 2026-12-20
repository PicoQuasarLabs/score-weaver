<h1 align="center">ScoreWeaver</h1>

<p align="center"><strong>简体中文</strong> · <a href="README.md" lang="en">English</a></p>

<p align="center">
  <strong>多声部扒谱与同步跟练</strong><br>
  从演奏录音或视频中提取分谱和 MIDI，跟着原声看谱，逐音复听。
</p>

## 选择版本

| 使用环境 | 调用方式 | 使用指南 | 源码分支 | 手动下载 |
| --- | --- | --- | --- | --- |
| **Codex** | `$score-weaver` | [Codex 中文指南](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.zh-CN.md) | [`codex`](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) | [Codex ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/codex.zip) |
| **Claude Code** | `/score-weaver` | [Claude Code 中文指南](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md) | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [Claude Code ZIP](https://github.com/PicoQuasarLabs/score-weaver/archive/refs/heads/claude-code.zip) |

`main` 是项目首页，默认下载的 ZIP 只含项目说明和维护文件。**安装请选上表中的版本**。两个版本可以共存，独立升级。

<p align="center">
  <img src="docs/assets/score-weaver.gif" width="932" alt="六线谱随播放滚动，指板用亮绿色标出当前落指，用青色预告下一音">
  <br>
  <em>两小节原创乐句，96 BPM。跟练时可以变速、循环，或只看一个声部。</em>
</p>

## 安装

把对应的一句发给能联网并使用本机终端的助手。首次配置请预留数 GB 空间。支持 Windows x64 和搭载 Apple 芯片的 Mac（macOS 14 及以上）。

### 把仓库链接发给 Codex

```text
请从 https://github.com/PicoQuasarLabs/score-weaver/tree/codex 安装并配置 ScoreWeaver 的 Codex 版，核对技能路径和模型状态。
```

### 在 Claude Code 中安装

```text
请从 https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code 安装并配置 ScoreWeaver 的 Claude Code 版，核对技能路径和模型状态。
```

**手动安装**　解压对应的 ZIP，在含 `install.py` 的目录运行 `python -B install.py --models`。

**已有用户**　原来从 `main` 安装的 Codex 版可以继续使用。下次升级请从 `codex` 分支获取源码，在新检出的目录运行 `python -B install.py --models --upgrade`。项目级安装请沿用原来的 `--project DIR`。Claude Code 仍使用 `claude-code`。历史 [v1.4.0 发布包](https://github.com/PicoQuasarLabs/score-weaver/releases/tag/v1.4.0) 仅适用于 Codex。

## 第一次使用

附上一段有权处理的录音，建议先试 10 到 30 秒。

**Codex · 指定声部**

```text
$score-weaver 只提取贝斯，生成 MIDI 和同步跟练页，把音高存疑的位置标出来。
```

**Claude Code · 自动识别**

```text
/score-weaver 自动识别乐器，为能分离的声部生成分谱和 MIDI，再做一个可以切换声部的跟练页。
```

两个版本都支持以上请求，使用时换成对应的调用前缀即可。

## 逐音复听

循环一小段录音，对照原声、分轨和谱面音高，检查和弦与弦位。自动转录是初稿，两把吉他混在同一轨时可能无法分开。确认后再修改原谱，复听笔记可以单独导出。

[Codex 复核流程](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.zh-CN.md#逐音复听) · [Claude Code 复核流程](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md#逐音复听)

## 许可与隐私

分析在本机运行。分享前请检查音频、文件名、视频帧和复听笔记。代码与文档采用 [MIT](LICENSE)，模型权重及第三方依赖另有许可。详见 [Codex 许可说明](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.zh-CN.md#许可与隐私)和 [Claude Code 许可说明](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md#许可与隐私)。

[开发与分支说明](CONTRIBUTING.zh-CN.md) · [Codex 安装测试](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml?query=branch%3Acodex) · [Claude Code 安装测试](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml?query=branch%3Aclaude-code)

PicoQuasar Labs · 作者 PicoQuasar
