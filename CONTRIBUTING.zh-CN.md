# 维护 ScoreWeaver

[English](CONTRIBUTING.md) · [返回仓库首页](README.zh-CN.md)

## 先选分支

| 修改范围 | 开发基线和 PR 目标 | 安装说明 | 使用指南 |
| --- | --- | --- | --- |
| Codex 或仓库首页 | [`main`](https://github.com/PicoQuasarLabs/score-weaver/tree/main) | [AGENTS.md](AGENTS.md) | [Codex](docs/codex/README.zh-CN.md) |
| Claude Code | [`claude-code`](https://github.com/PicoQuasarLabs/score-weaver/tree/claude-code) | [CLAUDE.md](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/CLAUDE.md) | [Claude Code](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md) |

两个分支各有完整的 `score-weaver/`、安装器和测试，开发、升级和发布可以各自进行。两边都需要的修复，只移植相关改动并分别验证。直接整支合并会覆盖各自的技能说明、注册和升级逻辑。

需要同时开发时，建议用两个工作目录。例如，当前仓库在 `main` 上，且 `origin/claude-code` 已更新，可在相邻目录新建 Claude Code 工作分支。

```sh
git worktree add -b fix/claude-example ../score-weaver-claude origin/claude-code
```

## 文件分工

- 根目录中英文 README 负责选版和快速上手，跨版本链接写明分支。详细步骤放在各分支的 `docs/<版本目录>/` 下，中英文同步修改。同一分支内使用相对链接。
- `score-weaver/` 可单独安装，保留其中的许可证、脚本、参考文档和 HTML 资源。仓库安装入口、测试和使用指南留在技能包外。Codex 保留 `agents/openai.yaml`，Claude Code 保留自己的元数据和路径处理。
- 仅在对应版本调整安装路径、注册和备份逻辑。不要顺带向另一款工具注册技能。运行环境兼容时可以复用缓存。

## 提交前检查

在当前分支的仓库根目录运行 `python -B tests/check_edition.py`，检查文档、元数据和注册路径。涉及安装器或扒谱流程时，再按对应指南验证。[Codex 检查步骤](docs/codex/README.zh-CN.md#验证) · [Claude Code 检查步骤](https://github.com/PicoQuasarLabs/score-weaver/blob/claude-code/docs/claude-code/README.zh-CN.md#验证)。测试安装使用临时项目，升级一版后核对另一版文件内容保持不变。

## 发布与版本

分别核对源码和安装包中 `metadata.hosts` 与 `metadata.version`。已有的 `v1.1.1`、`v1.2.0`、`v1.3.0` 和 `v1.4.0` 标签属于 Codex，保留原标签与附件。后续新标签和压缩包名称带上版本归属，例如 `codex-vX.Y.Z` 和 `claude-code-vX.Y.Z`。两个版本可以独立发版。下载链接指向具体分支或标签，避免把用户引到另一版的最新发布。

打包时只取已纳入版本控制的源文件，排除个人录音、模型缓存、凭据、生成的乐谱和本机设置。
