# jike-web-state-machine

用 ego-browser 操作即刻网页版（web.okjike.com）的状态机：从探针识别登录二维码、二维码过期、限流、关注流、通知、收藏、个人主页、帖子详情等状态，再选择唯一安全动作。策略优先，不是固定点击脚本。

本文用 `<SKILL PATH>` 表示包含 `SKILL.md` 的技能目录；运行命令前替换为实际路径。

## 来源

本机自研（2026-12-12），基于 ego-browser；无上游仓库。原目录与安装副本：`~/.prime/agent/skills/jike-web-state-machine`。仓库副本与安装副本需手工同步。

## 触发

当需要读即刻关注流、收藏或通知，检查加入的圈子，把登录二维码转发到纯文本聊天，或在预览 + 明确确认后发布帖子时使用。不用于自动登录或验证码处理。

## 快速开始

```bash
cd "<SKILL PATH>"
python3 scripts/test_jike_state.py     # 离线分类回归
```

分类入口：

```python
import sys; sys.path.insert(0, "<SKILL PATH>/scripts")
from jike_state import classify
state = classify({"url": url, "notices": notices, "has_qr_canvas": has_qr,
                  "qr_expired": expired, "has_token": has_token, "cards": cards})
```

状态优先级固定：限流通知 → 登录/过期 → 收藏 → 通知 → 我的圈子 → 关注流 → 个人主页 → 详情 → unknown。unknown 没有允许动作，只能重新探针。

## 文件

```
SKILL.md
scripts/jike_state.py        # 分类器
scripts/test_jike_state.py   # 回归测试
references/operations.md     # 已验证的页内 API、DOM 选择器、二维码转发配方
fixtures/*.json              # 真实探针样本
```

## 限制

- **限流不重试**：出现「操作过于频繁 / 访问太频繁」就按预算等待，不重复同一写操作。
- **登录交给用户**：不自动登录、不处理验证码；二维码用 `qr-login-relay` 转成文本。
- **发布有门禁**：先截图预览，展示正文/图片/圈子并取得明确「发」，写前重读输入区；超时或结果未知不重试。
- **单飞**：一个页面、一个动作；同一账号不开并行标签页。
- **预算**：每会话 20 次页面读、50 页 API；用完即停。
- **只认平台通知**：不扫描帖子正文猜风控信号。
- **虚拟列表**：收藏页滚动 `.mantine-ScrollArea-viewport`，不是 `window`；完整列表优先走页内 API。

## 验证

`python3 scripts/test_jike_state.py` 用 `fixtures/` 的 6 个真实探针样本覆盖状态优先级；页面交互与发布会话未自动化。
