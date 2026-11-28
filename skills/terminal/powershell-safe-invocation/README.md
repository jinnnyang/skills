# powershell-safe-invocation

Windows PowerShell 安全调用规范：native 程序参数数组传递、`&` 调用、`$LASTEXITCODE` 捕获、splatting、`-LiteralPath`、`Start-Process` 等场景的正确写法与反模式。

## 触发条件

- 在 Windows 上编写或运行 PowerShell 时，尤其涉及 native 程序调用、引号路径、转义、pwsh、Start-Process、文件操作或 shell 排错。

## Provenance

- **Origin**: https://github.com/Misaka-Mikoto-Tech/agent-skills （`skills/powershell-safe-invocation`）
- **License**: MIT（见本目录 `LICENSE`，版权 2026 Misaka Mikoto；上游仓库整体 MIT）
- **Vendor 范围**: `SKILL.md`、`reference.md`、`LICENSE`，与上游 main 一致。
- **Vendor 范围**: `SKILL.md`、`reference.md`、`LICENSE`，与上游 main 一致（vendor 于 2026-10-23，本仓库 commit d05a953）。
- **本地改动**: 无。
