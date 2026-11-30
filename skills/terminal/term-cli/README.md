# term-cli

将交互式终端能力交给 AI agent：在 tmux 托管的分离会话里跑 dev server、调试器（pdb/gdb）、REPL、SSH、交互式安装器等不阻塞；配合 `term-assist` 由人类接管输密码/MFA。

## 触发条件

- 需要运行交互式或长时间驻留的程序而不阻塞：dev server、REPL、调试器、数据库 shell（psql/mysql）、SSH、编辑器（vim/nano）等 TUI 程序。

## Provenance

- **Origin**: https://github.com/EliasOenal/term-cli
- **License**: BSD-3-Clause-Clear（见本目录 `LICENSE`，上游要求保留版权与许可声明）
- **Vendor 范围**: `SKILL.md`、`term-cli`、`term-assist`、`LICENSE`、`install.sh`、`tests/`（pytest 用例，依赖见 `tests/requirements-test.txt`）、`assets/`（logo 与演示图）。2026-11-30 补齐首收编时未带入的 `tests/`、`assets/`；上游 `.github/` CI 流水线与发布脚本（pyproject、release.sh、RELEASING.md 等）属开发设施，未带入。
- **同步上游**: 以 `README.md` 为准（本文件；上游原 README 见 repo）——变更时对照上游 commit 重新拉取上述文件。
- **本地改动**: 无（文件与上游 main 一致，仅加本 README）。

## Windows 兼容性

`term-cli` 硬依赖 **tmux**，Windows 原生不可用；需在 WSL 或 MSYS2/Git-Bash（含 tmux 包）下运行。
