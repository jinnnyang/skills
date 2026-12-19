# iPhone（占位）

本机尚未接入 iPhone，以下为已知约束，接入后按实测更新。

## 接入需要什么

- Windows 缺 Apple 设备驱动：先装 Microsoft Store 的 **Apple Devices**（或 iTunes），否则 Pinky 看不到 iPhone。
- Pinky 对 iOS 有两种驱动：
  - iOS 16–17.3：WebDriverAgent（USB）。
  - iOS 17.4 及以上：自装 helper（「Pinky on the iPhone」，CoreDevice + 辅助功能）。
- 低于 iOS 27 且没有 helper 时，只能读屏和打开 App：`phone_tap` / `phone_swipe` / `phone_type` / `phone_key` 返回 `unsupported`。
- iOS 没有 Pinky 文件夹：`phone_files` 的 `list` / `upload` 作用在电脑侧目录，`pull` / `push` 返回 `unsupported`。
- 首次连接要信任这台电脑并在手机上解锁；重启后需要再解锁一次。

## 与 Android 的差异

| 事项 | Android | iPhone |
|---|---|---|
| 装包 | `.apk` / split APKs | `.ipa` 或开发签名的 `.app`，且描述文件包含该设备 |
| 文件互传 | `/sdcard/Pinky` 双向 | 只能电脑侧 + 安装用途 |
| 后台工作 | 有伴侣 App 时可用虚拟屏 | 无对应机制 |
| 读屏速度 | 约 70 ms（伴侣） | 依赖 helper，Wi-Fi 下每步更慢 |

## 接入后要做

1. 更新 `references/devices.md` 增加一行。
2. 用 `phone_connect` + `phone_observe` 跑一次只读任务，记录实际能力。
3. 把 `unsupported` 的工具补进本文件。
