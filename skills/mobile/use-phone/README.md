# use-phone

操作真实 Android 手机：优先 Pinky MCP（`phone_connect` / `phone_observe` / `phone_handoff`），adb 只做只读状态查询；不手动操作 adb server，不用虚拟屏。

## 来源

本机自研（2026-12-14（2026-12-19 补 Pinky/adb 细节））。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/use-phone`。仓库副本与安装副本需手工同步。

## 触发

Operate the user's real phone — read the screen, tap, type, open apps, install APKs, move files, check USB/Wi-Fi debugging — through Pinky's phone_* MCP tools, adb, or Termux SSH. Use when a request mentions 手机 / 用我手机 / 手机上看看 / 装到手机 / 卸载 / 传文件 / 截图 / Pinky / adb, or when a task needs a real device rather than an emulator. Android is covered fully; iPhone is a placeholder until a device is connected.

## 文件

```
  references/adb.md
  references/devices.md
  references/ios.md
  references/pinky.md
SKILL.md
```
