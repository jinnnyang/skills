# agent-desktop

## 来源

- 上游：https://github.com/vercel-labs/agent-desktop（Apache-2.0）
- vendored：`skills/agent-desktop/SKILL.md`，2026-12-04；2026-12-14 从本机安装副本回收并追到上游 `main` @ `e0f9adf`（v1.4.1 文本）
- 详见 [VENDORED.md](VENDORED.md)

## 触发

需要操作桌面 GUI 应用时使用：观察控件、点击、输入、菜单导航、窗口管理、启动应用、读取通知等。
通过系统辅助功能树工作（macOS AX / Windows UIA / Linux AT-SPI），不用截图和像素匹配。

前提：已安装 CLI（`npm i -g agent-desktop`）；macOS 需辅助功能权限，截图另需屏幕录制。
首次使用跑 `agent-desktop status`，并按 `agent-desktop skills get desktop` / `skills get platform` 的版本配套指南操作。
