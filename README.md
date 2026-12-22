# Personal Skills

基于 [Agent Skills 标准](https://agentskills.io/specification)（Anthropic 主导的开放规范）的个人技能库。技能是自包含目录：一个 `SKILL.md`（YAML frontmatter + 指令正文），可选 `scripts/`、`references/`、`assets/`。

## 仓库结构

```
skills/
├── .claude-plugin/marketplace.json  # Claude Code 插件市场注册表（由 scripts/gen_marketplace.py 生成）
├── skills/
│   ├── documents/
│   │   ├── ...                      # Office/PDF 文件格式处理（docx、pptx 等）
│   │   ├── pdf/                     # PDF 全场景处理（vendor 自 Doubao v20，纯本地 Python，仅个人内部使用）
│   │   └── sheet/                   # 本地 Excel/CSV 全场景（vendor 自 Doubao v4.2.0，已解耦在线表格，仅个人内部使用）
│   ├── engineering/                 # 软件工程工作流（vendor 自 mattpocock/skills, MIT）：grilling/to-spec/to-tickets/code-review/diagnosing-bugs/retro 等；另含 johnqtcg/awesome-skills 的 Go 评审/测试/迁移/文档等 37 件（MIT）
│   │   └── codebase-inspection/     # pygount 代码量/语言占比统计（vendor 自 Hermes 内置技能, MIT）
│   ├── mechanical/                  # 机械 CAD 设计与制造（vendor 自 text-to-cad v0.11.25 / agentcad / cad-skills / OmniCAD-Skill, MIT·Apache）：3D 建模、PDF 工程图、2D DXF、宿主 CAD 自动化、3D 打印与下料
│   │   ├── build123d-3d-modeling/   # 3D 零件/装配体/机构/2D 轮廓（build123d + OCCT），DFM 可制造性检查
│   │   ├── 3d-to-pdf-drawing/       # 由 3D 几何投影带尺寸 PDF 工程图（三视图/孔标注/标题栏）
│   │   ├── agentcad-3d-loop/        # agentcad CLI：agent 3D 反馈闭环（Inspect→Build→Validate→Deliver，STEP/渲染/指标）
│   │   ├── host-cad-automation/     # 驱动宿主 CAD（AutoCAD/中望/浩辰）自动化绘图（COM/AutoLISP）
│   │   ├── gb-cad-standards/        # 国标制图规范与设计方法（判断怎么设计才对）
│   │   ├── omnicad-2d-drafting/     # 2D DXF 制图与证据驱动 OQA 核验（vendor 自 Haruhi764/OmniCAD-Skill v1.3.0）
│   │   ├── sendcutsend-preflight/   # 下料下单前对照 SendCutSend 指南/目录/规格预检 DXF/STEP
│   │   └── orca-slicer-3d-print/    # OrcaSlicer 切片 G-code，Bambu Connect / 其他 FDM 打印机交付
│   ├── github/
│   │   ├── ...                      # GitHub 工作流（gh CLI / git）；2026-12-22 收编 create-pr / git-commit / go-ci-workflow（vendor 自 johnqtcg/awesome-skills, MIT）
│   │   ├── github-state-machine/    # GitHub 三态状态机（自研：session/page/result）
│   │   └── update-from-github/      # GitHub 子树镜像更新工具（自研：全量备份+覆盖+迁移提示）
│   ├── knowledge/
│   │   ├── karpathy-llm-wiki/       # Karpathy 式个人 LLM 知识库（vendor 自 Astro-Han, MIT）
│   │   ├── deep-research/           # 带证据校验的研究框架（vendor 自 johnqtcg/awesome-skills, MIT）
│   │   └── google-search/           # Google 式搜索与检索词（vendor 自 johnqtcg/awesome-skills, MIT）
│   ├── subagents/
│   │   ├── ...                      # 外部编码智能体委托（Codex/Claude Code/OpenCode/prime-agent）
│   │   └── handoff/                 # 跨代理/跨 session handoff 文档导出（vendor 自 mattpocock/skills；后台变体并入 claude-code 技能）
│   ├── terminal/
│   │   ├── term-cli/                # 交互式终端会话控制（vendor 自 EliasOenal/term-cli, BSD-3-Clause-Clear）
│   │   └── powershell-safe-invocation/  # PowerShell 安全调用规范（vendor 自 Misaka-Mikoto-Tech, MIT）
│   ├── browser/
│   │   ├── chrome-cdp/              # 本地 Chrome 会话检查与操作（vendor 自 pasky/chrome-cdp-skill, MIT）
│   │   ├── playwright-cli/          # 浏览器自动化 / Playwright 测试（vendor 自 microsoft/playwright-cli, Apache-2.0）
│   │   ├── xhs-session-state-machine/       # 小红书网页状态机（自研，ego-browser）
│   │   ├── opencode-console-web-state-machine/ # OpenCode Console 状态机（自研，ego-browser）
│   │   ├── douyin-web-state-machine/        # 抖音网页状态机（自研，只读采集/视频与图文归档）
│   │   ├── douyin-to-wiki/                  # 抖音采集→归档→转写→LLM Wiki raw 的工作流编排（自研 v1）
│   │   ├── jike-web-state-machine/          # 即刻网页状态机（自研，ego-browser）
│   │   ├── qianwen-audioread-web-state/     # 千问音视频速读状态机（自研，转写/导出/删除门禁）
│   │   └── qr-login-relay/                  # 扫码登录转发为文本二维码 + 后台看守（自研）
│   ├── desktop/
│   │   ├── ths-state-machine-intel-mac14/   # 同花顺 macOS 桌面状态机（自研，Intel Mac/macOS 14）
│   │   └── zhezhengding-state-machine-windows/      # 浙政钉桌面版 GUI 状态机（自研，Windows，含群文件下载）
│   ├── mobile/
│   │   ├── use-phone/                       # 操作真实 Android 手机（Pinky MCP / adb / Termux SSH，自研）
│   │   ├── bankcomm-state-machine-android/  # 交通银行余额状态机（自研，只读）
│   │   ├── icbc-state-machine-android/      # 工商银行余额/明细状态机（自研，只读）
│   │   ├── ccb-state-machine-android/       # 建设银行余额/明细状态机（自研，只读）
│   │   ├── cmb-state-machine-android/       # 招商银行余额/车贷状态机（自研，只读）
│   │   ├── mybank-state-machine-android/    # 网商银行余利宝/周利宝状态机（自研，只读）
│   │   ├── galaxy-state-machine-android/    # 银河证券资产状态机（自研，只读）
│   │   ├── zheliban-state-machine-android/  # 浙里办公积金状态机（自研，只读）
│   │   ├── alipay-state-machine-android/    # 支付宝总资产/月度账单状态机（自研，只读）
│   │   ├── wechat-state-machine-android/    # 微信零钱/零钱明细状态机（自研，只读，OCR）
│   │   ├── xiaopeng-state-machine-android/  # 小鹏汽车 App 家充桩/订单状态机（自研，只读）
│   │   └── wxxq-state-machine-android/      # 王者万象棋对局状态机（自研，OCR 分类器）
│   ├── gitnexus/
│   │   └── ...                      # GitNexus 代码知识图谱 12 件套（bundled 自 npm gitnexus 1.6.12, 仅供个人内部使用）
│   ├── personal/
│   │   ├── fireflyiii-account/      # 记账判断层（自研）：会计知识路由 + 借贷平衡核验
│   │   ├── fireflyiii-admin/        # Firefly III 操作（自研）：账户/交易/预算/报表/导入导出
│   │   ├── fireflyiii-audit/        # Firefly III 独立只读审计（自研）：余额勾稽、分类、重复候选、凭证覆盖、PASS/FAIL 报告
│   │   ├── firefly-monthly-reconcile/  # Firefly III 月度对账 SOP（自研）：逐账户对平、补录/对账调整
│   │   ├── omniroute-admin/         # OmniRoute 网关管理 API（自研，地址与密钥首跑配置，无内置默认）
│   │   ├── llm-wiki/                # LLM Wiki 兼容别名（自研；实现与命令在 llm-wiki-admin）
│   │   ├── llm-wiki-admin/          # LLM Wiki 维护与查询（自研：自包含；队列/重试/Review/页面/运维 + status/search/read/chat；Windows launcher）
│   │   ├── wechat-ilink/            # 微信 iLink Bot 网关控制面（自研）
│   │   └── pc-optimizer/            # 电脑清理与性能优化（vendor 自 Doubao，仅个人内部使用）
│   ├── communication/
│   │   ├── agentmail/               # agent 自有托管邮箱（vendor 自 Hermes 可选技能, MIT）：收发/线程/OTP/webhook
│   │   └── mail-139/                # 139 邮箱 IMAP/SMTP 收发（自研，Python 标准库）：列信/搜索/读信/附件/发信
│   ├── creative/
│   │   ├── human-signal/            # 去 AI 味写作（vendor 自 Doubao 桌面端技能，仅个人内部使用）
│   │   ├── constructive-thinking/   # 向领导汇报/presentation 的结构化思考（vendor 自 johnqtcg/awesome-skills, MIT）
│   │   └── tech-doc-writer/         # 技术文档写作/评审（vendor 自 johnqtcg/awesome-skills, MIT）
│   ├── finance/
│   │   └── stock-*/                 # 美股投研 7 件套（vendor 自 johnqtcg/awesome-skills, MIT）
│   ├── media/
│   │   ├── local-transcript/        # 本地音视频转写（vendor 自 johnqtcg/awesome-skills, MIT）
│   │   └── yt-dlp-downloader/       # yt-dlp 下载工作流（vendor 自 johnqtcg/awesome-skills, MIT）
│   ├── design/
│   │   ├── visualization/           # 统一可视化（ECharts/HTML-SVG/原图叠加，vendor 自 Doubao，仅个人内部使用）
│   │   └── html-page/               # 单页 HTML 开发 + 截图自检（vendor 自 Doubao，仅个人内部使用）
│   └── meta/
│       ├── skill-creator/           # 元技能：创建/测试/评估/优化其他技能（源自 anthropics/skills, Apache-2.0）
│       ├── skill-creator-for-work/  # 字节版技能创建指南（vendor 自 Doubao 桌面端技能, Apache-2.0）
│       ├── skills-ecosystem/        # 元技能：用 npx skills 管理技能生态（发现/安装/更新/移除，自研，参考 vercel-labs/skills docs, MIT）
│       ├── verifier-hub/            # 产物确定性校验 CLI（vendor 自 Doubao 桌面端技能，仅个人内部使用）
│       ├── gui-state-machine-skill/ # 元技能：把网站流程整理成状态机技能（自研）
│       ├── troubleshooting-sop/     # 元技能：失效排查与故障诊断方法论（自研：七步骨架/报告模板）
│       └── writing-for-agents/      # 元技能：给 agent 写文档的方法论（vendor 自 mattpocock/skills, MIT）
├── spec/
│   └── agent-skills-spec.md         # 规范指针（正文见 agentskills.io/specification）
├── template/
│   └── SKILL.md                     # 新建技能的最小模板
├── runtime/                         # 跨技能共享的独立 CLI / 包 / 小型应用本体（每工具一份 MANIFEST.md）
├── docs/
│   ├── skill-library-reorg.md       # 分类目录改造方案
│   ├── skill-runtime-packaging.md   # 技能工具包安放规范（五档分类 / MANIFEST / 更新策略 / 校验规则）
│   ├── commit-convention.md         # 提交信息规范（类型 / 收编映射表 / 粒度 / 三处记录一致性）
│   └── commit-template.txt          # git 提交信息骨架（git config commit.template 指向此文件）
├── scripts/
│   ├── gen_marketplace.py           # 扫描 skills/ 生成 marketplace.json 注册表
│   └── check_skills.py              # 结构 / README / 注册表 / 工具包安放合规校验
├── README.md
└── .gitignore
```

## 当前状态

- `knowledge/karpathy-llm-wiki`：vendor 自 [Astro-Han/karpathy-llm-wiki](https://github.com/Astro-Han/karpathy-llm-wiki)（MIT，基线 `eafcc77`）。个人 LLM 知识库：raw/ 不可变材料 + wiki/ 编译文章，Ingest/Query/Lint 三操作，`scripts/check_evidence.py` 校验证据不变量（纯标准库）。2026-11-30 补齐首收编时漏带的 examples/tests/assets/.gitignore，`tests/` 52 项本地通过。
- 2026-12-22 全量收编 [johnqtcg/awesome-skills](https://github.com/johnqtcg/awesome-skills)（MIT，基线 commit `7c6e014`，2026-12-18）：上游 53/53 个技能全部带入，按作用对象重分类 — `engineering` 37（Go 评审 9 件、测试 8 件、数据库/缓存/消息/可观测性、迁移与文档等）、`github` 3（create-pr / git-commit / go-ci-workflow）、`finance` 7（US-equity 投研 7 件）、`knowledge` 2（deep-research / google-search）、`creative` 2（constructive-thinking / tech-doc-writer）、`media` 2（local-transcript / yt-dlp-downloader）。上游 `references/`、`scripts/`、`scripts/tests/` 与 golden fixtures 原样随目录带入；每个技能补 README（触发条件 + Origin/Authors/License/scope）与上游 MIT `LICENSE` 副本，`SKILL.md` 未改。`knowledge/deep-research` 另安装到本机 `~/.prime/agent/skills/deep-research`。
- `browser/xhs-session-state-machine`、`browser/opencode-console-web-state-machine`、`meta/gui-state-machine-skill`、`desktop/ths-state-machine-intel-mac14`：2026-12-08 从本机安装目录/本地项目收编的自研技能；`ths` 的 `bin/ocr`、`bin/ThsClick.app` 为平台编译产物，不入库，构建方式见 README。
- `browser/douyin-web-state-machine`、`browser/jike-web-state-machine`、`browser/qianwen-audioread-web-state`、`browser/qr-login-relay`：2026-12-10~12 从 `~/.prime/agent/skills` 收编的自研状态机技能（ego-browser）。`douyin` 的 `data/`（媒体归档）与 `qianwen` 的 `exports/`（转写结果）已 gitignore；`qr-login-relay` 依赖 `qrcode[pil]`，`qianwen` 的目录合并依赖 `imageio-ffmpeg`（也能自动发现 kernel venv 自带二进制），见各自 `requirements.txt`。2026-12-14 同步：图文正文截断/传输失败判定、视频增量核对、raw 去重与下载跳过。
- `github/github-state-machine`：2026-12-11 收编的自研 GitHub 状态机；API/`gh` 优先、浏览器回退，fixtures 为探针与分类样本。
- `personal/llm-wiki`、`personal/llm-wiki-admin`：2026-12-12 收编的自研本机 wiki 查询/维护技能。`llm-wiki-admin` 已自包含（内置 `scripts/llm_wiki.py`、`config.example.json`、Windows launcher），可单独安装，负责队列、Review、页面、运维，并提供 status/search/read/chat；2026-12-14 起 `llm-wiki` 退化为兼容别名（CLI 与 `import llm_wiki` 转发到 admin），不再维护第二份实现。`llm-wiki-admin` 同时补充了新建项目与导入流程文档。token 不入库。
- `browser/douyin-to-wiki`：2026-12-14 新建的工作流编排技能（v1）。串起 `douyin-web-state-machine`、`qianwen-audioread-web-state`、`llm-wiki-admin`；自身只维护 manifest、阶段、差量、幂等门禁和 wiki 导入，不复制选择器/API/状态策略。
- `personal/fireflyiii-admin`、`personal/fireflyiii-account`、`personal/firefly-monthly-reconcile`、`mobile/*`（`use-phone` + 10 个 `*-state-machine-android`）、`desktop/zhezhengding-state-machine-windows`、`meta/troubleshooting-sop`：2026-12-19 从 `~/.prime/agent/skills` 同步的自研技能。`fireflyiii-admin` 增 §11 对账（余额校准）与账户类型/改期初字段规则；`fireflyiii-account` 增 PR14–PR20 对账规则；新增月度对账 SOP、Android 手机状态机套件（原 `*-android-sm` 更名）、浙政钉桌面 GUI、失效排查方法论。
- `mobile/xiaopeng-state-machine-android`：2026-12-21 新增小鹏汽车 App 只读状态机（我的家桩/家充设置/服务记录/商城订单）；`mobile/cmb-state-machine-android` 增 `S_FENCE`（录屏围栏用 `phone_handoff` 请机主处理）规则；`meta/gui-state-machine-skill` 增隐藏入口展开规则与稳定只读路径批量执行规则（经 Haiku 审阅后写入）。
- `personal/*`：fireflyiii 系、wechat-ilink、anytype-wiki 为自研（前两者 2026-11-28、anytype-wiki 2026-12-08 从 `~/.prime/agent/skills` 收编；安装副本仍在用，更新需双向手工同步）；pc-optimizer vendor 自 Doubao（改名，无平台耦合）。
- `documents/pdf`、`documents/sheet`：vendor 自 Doubao（2026-11-28）。pdf 纯本地 Python；sheet 已完成平台解耦（删飞书引擎与上传链路，仅本地 Excel/CSV）。两者填补原「docx/pdf/xlsx 按需自研」待办中的 pdf 与 xlsx 空缺。
- `github/update-from-github`：自研通用工具（2026-11-29）：GitHub 子树镜像更新，哈希比对、全量备份、迁移提示；参数 --remote/--local/--dry-run/--yes。
- `gitnexus/*`：2026-12-14 从 npm `gitnexus` 1.6.6 追到 1.6.12。原有 6 个技能更新，`gitnexus-pr-review` 上游移除，新增 `gitnexus-lfg`、`gitnexus-plan`、`gitnexus-work`、`gitnexus-review`、`gitnexus-pdg-query`、`gitnexus-taint-analysis`；子目录 references/ci-personas/scripts 一并带入。
- `browser/*`、`gitnexus/*`、`subagents/codexhost-delegation`、`github/github-issue-to-pr`、`engineering/` 新增 5 个 mattpocock misc：2026-11-28 从本机 agent 安装目录（`~/.agents/skills`）收编，来源见各自 README。
- `meta/skills-ecosystem`：自研。用 `npx skills` CLI（vercel-labs/skills, MIT）管理开放技能生态：发现（skills.sh + `find`）、安装（`add`、范围/symlink/锁文件）、`check`/`update`/`remove`/`use`，以及 `npx skills add jinnnyang/skills` 从本仓库直装（已实测）。
- `meta/skill-creator`：源自 anthropics/skills（Apache-2.0），含 agents/、scripts/、eval-viewer/ 全管线。
- `documents/pptx`：自研 PPTX 技能（SKILL.md、脚本、校验器均为原创；XSD 来自 ECMA-376/W3C 官方发布，许可见其 SCHEMAS-LICENSE.md）。
- `terminal/term-cli`：vendor 自 [EliasOenal/term-cli](https://github.com/EliasOenal/term-cli)（BSD-3-Clause-Clear），含 SKILL.md、term-cli/term-assist 脚本、LICENSE、install.sh，2026-11-30 补齐 tests/ 与 assets/；硬依赖 tmux，Windows 需 WSL/MSYS。见其 README.md。
- `terminal/powershell-safe-invocation`：vendor 自 [Misaka-Mikoto-Tech/agent-skills](https://github.com/Misaka-Mikoto-Tech/agent-skills)（MIT），SKILL.md + reference.md 原样拷贝。
- `engineering/*`（13 个）+ `subagents/handoff` + `meta/writing-for-agents`：vendor 自 [mattpocock/skills](https://github.com/mattpocock/skills) v1.3.1（MIT）。分类调整：原 productivity/engineering/in-progress 三桶按本仓库语义收进 engineering/（工作流）、subagents/（跨代理接力）、meta/（元技能）。每个技能剔除 `agents/openai.yaml`，LICENSE 随目录保留，详见各自 README.md。
- `mechanical/*`（4 个）：vendor 自 [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) v0.11.21（MIT，2026-11-30 收编；2026-12-11 更新至 v0.11.25）。`build123d-3d-modeling`（参数化建模/DFM）、`3d-to-pdf-drawing`（PDF 工程图）、`sendcutsend-preflight`（下料预检）、`orca-slicer-3d-print`（切片交付）；另有同日收编的 `agentcad-3d-loop`、`host-cad-automation`、`gb-cad-standards` 与 vendor 自 Haruhi764/OmniCAD-Skill v1.3.0 的 `omnicad-2d-drafting`（2D DXF 制图与证据驱动核验）。上游 `models/` 全量示例模型随技能带入（`build123d-3d-modeling/examples/`、`3d-to-pdf-drawing/examples/`，含简单件与展品模型）。`cad` 运行时（build123d + OCCT 内核）不随技能目录分发，按各技能 Setup 段用 `uv tool install --force cad` 按需安装（当前 0.11.25）；上游 fea、pcb、render、robot-simulation 四个技能本次未收编。
- 未收编（对委派工作流价值低）：implement、implement-spec、tdd、ask-matt、teach、wizard、wait-what、writing-beats/fragments/shape、pr、research、improve-codebase-architecture、setup-matt-pocock-skills。
- docx/pdf/xlsx 的 anthropic 原版技能为 source-available、不可再分发，存于本地参考目录（仓库外），后续按需自研替代。

## 添加一个新技能

1. 在 `skills/` 下建目录，写入 `SKILL.md`（frontmatter 必填 `name` + `description`，可选 `license`/`allowed-tools`/`metadata`/`compatibility`；`name` 限 kebab-case ≤64 字符，`description` 限 1024 字符且不得含尖括号）；
2. 推荐用 `skill-creator` 起草、评估、优化 description；
3. **判断工具包安放档位**（见 `docs/skill-runtime-packaging.md`）：纯文档只留 `references/`；轻量片段放 `scripts/`；小型可内联 CLI/库放 `bin/`+`lib/` 并附依赖清单；跨技能复用的独立工具入 `runtime/<tool>/`（附 `MANIFEST.md`）；重型原生内核/商业软件/云服务只在 README 记安装契约，本体不入库；
4. 运行 `python scripts/gen_marketplace.py` 同步 `.claude-plugin/marketplace.json`，再跑 `python scripts/check_skills.py` 全量校验；
5. 提交时按 `docs/commit-convention.md` 写详细提交信息：收编类必须记录上游来源、落点映射表、剔除与未收编、本地改造、运行时安放与验证结果。

## 使用 skill-creator

直接向 Claude 说"用 skill-creator 创建/改进/评估某个技能"即可触发。它内置完整流程：

- 访谈澄清意图 → 起草 SKILL.md → 写测试用例（`evals/evals.json`）
- 并行子代理评估（带技能 vs 不带技能对照组）→ 量化断言打分（grading.json）
- 聚合 benchmark → 浏览器审查（eval-viewer）→ 反馈迭代
- description 优化（train/test 分层防过拟合）→ 打包 `.skill`（package_skill.py）

## 快速校验

```bash
# 依赖：PyYAML（python -m pip install pyyaml 或 uv pip install pyyaml）
# 校验 skill-creator 结构是否合法（10 道验证门）
python skills/skill-creator/scripts/quick_validate.py skills/skill-creator
```

## 来源与许可

- `meta/skill-creator` 源自 [anthropics/skills](https://github.com/anthropics/skills)（Apache-2.0），`LICENSE.txt` 随目录保留。
- `documents/pptx` 为自研实现：SKILL.md 与脚本均为原创；`scripts/office/schemas/` 下的 XSD 是 ECMA-376（Ecma International，版权政策允许带声明分发）与 W3C 的官方标准文件，来源与声明见该目录 `SCHEMAS-LICENSE.md`。
- [johnqtcg/awesome-skills](https://github.com/johnqtcg/awesome-skills)（MIT，Copyright 2026 john.q.tcg）：2026-12-22 收编的 53 个技能每目录保留一份上游 `LICENSE` 副本，README 记录上游路径与基线 commit `7c6e014`；脚本、references、tests 原样带入。
- anthropics 的 `document-skills`（docx/pdf/pptx 原版、xlsx）：source-available、不可再分发，不随仓库分发；本地参考副本存于仓库外，仅作设计参考。

## 待办

- [x] marketplace.json 的 `name` / `owner` / `email` 已替换为实际标识（2026-10-15：email=jinnnyang@139.com）
- [x] 迁移自有技能（更名重组：skill-creator → meta/，自研 pptx 落地 documents/）
- [ ] docx/xlsx 按需自研替代（原版留在仓库外参考目录）
- [ ] 按分组扩充插件定义
