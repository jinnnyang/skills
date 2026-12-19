# adb 命令与排障

## 基本

```bash
adb devices -l                       # 只读，安全
adb -s <serial> shell getprop ro.product.model
adb -s <serial> shell pm list packages | grep <pkg>
adb -s <serial> shell dumpsys package <pkg> | grep -E "versionName|firstInstallTime"
```

## 安装 / 卸载

```bash
adb -s <serial> install -r app.apk          # 覆盖安装，保留数据
adb -s <serial> uninstall <pkg>             # 连同数据一起删
```

- 中文路径先复制到 ASCII 目录（例如 Pinky 的 `files/<serial>/`），否则部分工具链会乱码。
- 分片 APK 用 `install-multiple`；`.xapk` 只是 zip，先解出 base 和 split。

## 抓界面（不依赖 Pinky）

```bash
adb -s <serial> shell uiautomator dump /sdcard/window.xml
adb -s <serial> shell cat /sdcard/window.xml
adb -s <serial> shell screencap -p /sdcard/s.png
```

Git Bash 会把 `/sdcard/...` 转成 Windows 路径，命令前加 `MSYS_NO_PATHCONV=1`。

## 系统设置（只读优先）

```bash
adb -s <serial> shell settings get global adb_enabled
adb -s <serial> shell settings get global development_settings_enabled
adb -s <serial> shell settings list global | grep -iE "usb|adb|debug"
```

## 日志

```bash
adb -s <serial> logcat -d -v time | grep -iE "adb|usb" | tail -50
```

系统日志能回答「谁把 adb 关了」这类问题：找 `AdbDebuggingManager`、`UsbDeviceManager`、`StepOS*/OriginOS*` 的动静。

## 纪律

- Pinky 运行期间共用同一个 adb server（`127.0.0.1:5037`）。不要 `kill-server`，不要换另一个版本的 adb —— 会让设备反复 offline、镜像闪。
- 一次只跑一条重命令；安装大包时别同时抓 logcat。
- 能只读就别写；要改设置先备份原值。
