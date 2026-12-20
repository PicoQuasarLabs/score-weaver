# 维护 ScoreWeaver

[English](CONTRIBUTING.md) · [返回项目首页](README.zh-CN.md)

## 选择开发基线和 PR 目标

| 修改范围 | 目标分支 | 入口 |
| --- | --- | --- |
| 项目首页、版本导航、跨分支检查 | [`main`](https://github.com/PicoQuasarLabs/score-weaver/tree/main) | [README](README.zh-CN.md) · [AGENTS.md](AGENTS.md) · [CLAUDE.md](CLAUDE.md) |
| Codex 技能、安装、示例和测试 | [`codex`](https://github.com/PicoQuasarLabs/score-weaver/tree/codex) | [AGENTS.md](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/AGENTS.md) · [使用指南](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.zh-CN.md) |
| Claude Code 技能、安装、示例和测试 | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [CLAUDE.md](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/CLAUDE.md) · [使用指南](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md) |

`main` 是默认分支，只维护公共入口。原来的 Codex 代码和提交历史在 `codex` 上延续。旧仓库更新前请把未完成的工作保存在自己的分支上。后续 Codex 开发从 `origin/codex` 开始。

两版独立开发，通用修复按需移植并分别验证。整支合并容易覆盖各自的注册、安装和发版逻辑。创建 PR 时请检查目标分支。

## 同时开发两版

以下示例从干净的 `main` 工作目录开始，远程仓库名为 `origin`。两个版本分别放在相邻的工作目录，最后一条命令检查三个目录间的链接。

```sh
git fetch origin
git worktree add -b work/codex ../score-weaver-codex origin/codex
git worktree add -b work/claude-code ../score-weaver-claude-code origin/claude-code
python -B .github/scripts/check_navigation.py ../score-weaver-codex ../score-weaver-claude-code
```

维护 `main` 时同步更新中英文首页与语言切换链接。源码、ZIP 和详细指南都指向明确的版本分支。每版自行维护 `docs/<版本目录>/`、安装器和完整的 `score-weaver/`。技能包内保留许可证、脚本、参考文档和 HTML 资源。Codex 包含 `agents/openai.yaml`，Claude Code 保留自己的技能元数据。

## 验证

- [导航检查](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/edition.yml)用待验证的提交和另外两个分支检查链接、锚点与安装入口。每个版本还在自己的根目录运行 `python -B tests/check_edition.py`，验证本地链接并在临时项目中注册技能。
- [全新安装测试](https://github.com/PicoQuasarLabs/score-weaver/actions/workflows/install.yml)在版本分支的安装器、技能包或测试改动时运行，覆盖 Windows 和 Apple 芯片 Mac。在 `main` 手动触发可验证两版，在版本分支触发只验证该版。升级测试使用临时项目，核对另一版文件内容保持不变。
- [Codex 检查步骤](https://github.com/PicoQuasarLabs/score-weaver/blob/codex/docs/codex/README.zh-CN.md#验证) · [Claude Code 检查步骤](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md#验证)

## 发布

在对应版本分支上给已验证的提交打标签，核对源码和安装包中的 `metadata.hosts` 与 `metadata.version`。保留已有的 Codex 标签 `v1.1.1`、`v1.2.0`、`v1.3.0` 和 `v1.4.0`。新标签可用 `codex-vX.Y.Z` 和 `claude-code-vX.Y.Z`，压缩包名称也要标明版本归属。两个版本可以各自发版。

打包时只取已纳入版本控制的源文件，排除凭据、录音、模型缓存、生成的乐谱和本机设置。
