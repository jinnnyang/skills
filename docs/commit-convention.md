# 提交信息规范（Commit Message Convention）

> 定案日期：2026-11-30
> 适用范围：本仓库全部 git 提交
> 背景：上游仓库与本技能库**内容相近但结构差异大**（分类目录、技能改名、元数据剔除、运行时解耦、路径重排）。若提交历史里不固化"上游 ↔ 本地"的映射关系，后期几乎无法回溯一个技能从哪来、改了什么、为什么这么放。commit body 是跨技能追溯的索引，不能只靠各技能 README 兜底。

## 一、总则

- 采用 [Conventional Commits](https://www.conventionalcommits.org/) 前缀：`<type>(<scope>): <subject>`。
- **subject**：一句话说清做了什么，祈使句，不加句号；收编类必须带上游来源与基线版本。
- **body**：空一行后分节写动机、改动、映射、验证。能在 commit 里说清的结构决策，不留给后人猜。
- 一行 subject 建议 ≤ 72 字符；body 每行 ≤ 100 字符。
- 不写无信息量的 subject（如 "update skills"、"fix stuff"）。

## 二、提交类型

| 前缀 | 用途 | 典型场景 |
|---|---|---|
| `feat` | 新技能 / 新能力（自研或收编首次落地） | 自研技能、首次 vendor 一个上游技能 |
| `vendor` | 第三方技能/工具首次收编入库 | 从某上游仓库打包带入本地技能库 |
| `sync` | 已收编技能追上游版本升级 | 本地副本对齐上游新 tag/commit；更新 MANIFEST 版本记录 |
| `fix` | 缺陷修复 | 脚本逻辑、配置合并、校验误报 |
| `refactor` | 结构调整、分类校准、改名迁移 | 技能跨分类移动、目录重组 |
| `rename` | 技能改名（可并入 refactor，单独用更醒目） | 上游名 → 本地 kebab-case 名 |
| `docs` | 文档 / 规范 / 说明 | 本规范、README、参考文档 |
| `chore` | 工程设施 | .gitignore、CI、模板、gitattributes |

> 历史遗留：早期 `feat:` 兼用了收编语义；新提交按上表区分 `vendor`（首次收编）与 `sync`（追上游）。

## 三、收编 / 同步类提交：必填分节

`vendor`、`sync` 以及带收编性质的 `feat`，body 必须按以下小节写；某节不适用就写 `N/A`，不要省略小节标题。

### 1. 上游来源

- 仓库 URL、作者 / 组织、许可；
- 基线版本：tag / commit SHA / 日期（`v0.11.21`，commit `bc9d27d`，2026-11-29）；
- 若是本地工作区副本（无上游 URL），写明来源目录与取走日期。

### 2. 落点映射（核心，不可省）

表格记录上游路径到本地路径的对照与改名：

```markdown
## 落点映射
| 上游 (path) | 本地 (skills/<category>/<name>/) | 改名 | 许可 |
|---|---|---|---|
| skills/cad/ | skills/mechanical/cad-modeling/ | cad → cad-modeling | MIT |
| skills/engineering-drawing/ | skills/mechanical/cad-drawing/ | engineering-drawing → cad-drawing | MIT |
```

- 本地路径用仓库相对 posix 路径；
- 改名必须双向可查（上游名 ↔ 本地名）；
- 一个上游拆出多个本地技能，逐行列；多个上游合入一个 commit 时，每个上游单独成表。

### 3. 带入范围

- 随入的目录 / 文件 / 示例模型 / 测试 / 资产；
- 文件数或体量（如 `models/ 21 个示例目录`、`tests/ 52 项`）。

### 4. 剔除与未收编

- **剔除**：从上游副本里删掉了什么、为什么（平台耦合、本地统一剔除的元数据如 `agents/openai.yaml`、不可再分发、无用脚本）；
- **未收编**：上游有但本次没带进来的技能 / 模块 / 依赖清单及原因（范围外、重型内核、许可限制）。

### 5. 本地改造

- 解耦动作（删在线引擎 / 上传链路 / 平台特化引用）；
- 路径与跨技能引用改名；
- 脚本适配（Windows、启动器、编码、运行时检测）；
- 文档改写、示例替换。

### 6. 运行时安放

- 工具包档位（A 纯文档 / B 内联脚本 / C 捆绑 CLI 库 / D1 入 `runtime/` / D2 外部安装 / E 外部宿主服务，见 `docs/skill-runtime-packaging.md`）；
- 本体位置；外部安装契约（命令、版本约束、自检方式）。

### 7. 验证

- 跑了哪些校验 / 测试及结果：`check_skills.py 68/68 OK`、`pytest 52 passed`、本机实测项；
- 未验证项如实标注，不写"全部可用"。

### 8. 遗留 / 待办

- 待同步的外部安装副本、未验证平台 / 版本、已知限制、后续跟进项。

## 四、其他类型模板

### feat（自研）

```markdown
feat(<scope>): <一句话能力>

- 动机：解决什么问题 / 填补什么空缺
- 改动：做了什么（命令、文件、关键设计）
- 影响面：影响哪些既有技能 / 配置
- 验证：测试 / 自检结果
```

### fix

```markdown
fix(<scope>): <问题一句话>

- 现象 / 根因
- 修复方式
- 影响面与回归确认
```

### refactor / rename

```markdown
refactor(<scope>): <调整一句话>

- 调整前 → 调整后（路径 / 命名对照）
- 为什么调整；是否有引用方同步改动
- 注册表 / 校验是否同步
```

### docs / chore

动机 → 改动 → 影响面；chore 类说明设施作用与规避的问题。

## 五、粒度与分组约定

- **一次提交一个主题**：不同上游、不同类别（收编 / 修复 / 规范）分开提交，不混在一个大 commit。
- 批量收编多个上游时，**每个上游一个 commit**；同一上游的多个技能可同 commit，但映射表逐行列清。
- 收编本体与规范 / 工具链改动不混提。
- 提交前先跑 `python scripts/check_skills.py` 与 `python scripts/gen_marketplace.py --check`，结果写进对应 commit 的验证节。

## 六、三处记录的一致性

| 记录位置 | 随什么走 | 内容 |
|---|---|---|
| 技能 `README.md` 的 Origin / Local modifications 段 | 随技能目录走 | 该技能的来源、版本、许可、本地改动细节 |
| commit body（本规范第三节） | 随 git 历史走 | 提交批次内的上游 ↔ 本地映射、剔除、改造、验证 |
| `runtime/<tool>/MANIFEST.md` | 随工具本体走 | 外置工具的版本、依赖、自检、更新记录 |

三者保持一致；commit 是跨技能、跨批次追溯的索引，README 是单技能的随附档案，MANIFEST 是外置工具的版本台账。`sync` 提交须同步更新对应 MANIFEST 的更新记录节。

## 七、提交模板配置

仓库内提供可复用骨架：`docs/commit-template.txt`（`#` 开头为注释，提交时可删）。启用：

```bash
git config commit.template docs/commit-template.txt
```

该配置写在仓库本地 `.git/config`，不随仓库分发；新环境克隆后执行一次即可。

## 八、范例

### 正例（按规范写的收编 commit 骨架）

```text
vendor(mechanical): ingest 4 CAD skills from earthtojake/text-to-cad v0.11.21 (MIT)

## 上游来源
- https://github.com/earthtojake/text-to-cad, Thompson Labs LLC, MIT
- 基线 v0.11.21, commit bc9d27d (2026-11-29)

## 落点映射
| 上游 | 本地 | 改名 | 许可 |
|---|---|---|---|
| skills/cad/ | skills/mechanical/cad-modeling/ | cad → cad-modeling | MIT |
| skills/engineering-drawing/ | skills/mechanical/cad-drawing/ | engineering-drawing → cad-drawing | MIT |
| skills/sendcutsend/ | skills/mechanical/cad-sendcutsend/ | sendcutsend → cad-sendcutsend | MIT |
| skills/print3d/ | skills/mechanical/cad-print3d/ | print3d → cad-print3d | MIT |

## 带入范围
- cad-modeling/examples/：上游 models/ 21 个示例目录（除 drawings）
- cad-drawing/examples/：drawings/src 10 个图纸脚本 + lib
- references/ 随各技能带入

## 剔除与未收编
- 剔除：各技能 agents/openai.yaml（本地统一剔除的 Codex 元数据）
- 未收编：上游 fea / pcb / render / robot-simulation 四技能（本次范围外）

## 本地改造
- 技能名按本地 kebab-case 规范改名；跨技能引用改为本地技能名
- Setup 段改为外部 uv 工具按需安装说明

## 运行时安放
- D2：cad 内核（build123d + OCCT/OCP）不随技能目录分发；
  安装契约 `uv tool install --managed-python --python 3.14 cad`，见各技能 Setup 段

## 验证
- check_skills.py 68/68 OK；marketplace 注册表同步
- 内核建模→查看→导出链路未在本机实跑

## 遗留
- 上游 fea/pcb/render/robot-simulation 未评估是否后续收编
```

### 反例（不可接受）

```text
feat: ingest 16 skills from mattpocock/skills
```

只有 subject：16 个技能各自落到哪个分类、改了什么名、剔除了哪些文件、哪些上游模块未收编，全部无法从历史回溯，只能逐个翻 README 比对。
