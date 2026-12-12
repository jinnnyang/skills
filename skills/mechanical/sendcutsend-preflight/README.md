# sendcutsend-preflight

向 SendCutSend 下单前的预检：对照其公开的订购指南、目录与规格，检查待上传的 DXF / STEP 文件能否上传、所选材料 / 厚度 / 工艺是否可订，以及激光切割、CNC 铣削、折弯、攻牙、五金与表面处理各自的要求。

| Field | Value |
|---|---|
| Origin | Vendor 自 [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) v0.11.21（MIT，上游技能 `sendcutsend`）；2026-12-11 更新至 v0.11.25（tag 1166020） |
| Ingested | 2026-11-30 |
| Runtime source | `cad` 发行物源码存档 `runtime/cad/`：Python 内核（`packages/cad/`）与查看器前端（`packages/core`、`packages/ui`、`apps/web`、`apps/mcp`）；运行时按 SKILL.md 外部 `uv tool install cad` 安装，源码仅供审计对照 |
| Local modifications | 技能改名 `sendcutsend` → `cad-sendcutsend`；Setup 段改为外部 uv 工具按需安装说明；剔除 `agents/openai.yaml`；钣金规则引用改为 `../build123d-3d-modeling/references/manufacturing-sheet-metal.md` 2026-12-11 按功能侧重二次改名 `cad-sendcutsend` → `sendcutsend-preflight`； 2026-12-11 同步上游 v0.11.25：SKILL.md 更新（Setup 简化）、钣金参考路径保持本地相对路径、跨技能引用保持本地名；|

## 触发条件

- 用户提到 SendCutSend，或正在准备向该服务商下单，需要预检文件与工艺选型。
- 不负责零件或展开图的设计（build123d-3d-modeling 技能范畴）。
