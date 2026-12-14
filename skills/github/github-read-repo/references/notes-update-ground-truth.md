# 调研笔记更新与 Ground-Truth 校验

「更新某仓库的调研笔记」类任务的补充流程（拉取/分段读取见 SKILL.md 主流程）。

## 流程

1. **先读旧笔记全文**：记录其版本标注、日期、清单类内容（技能列表、目录结构、版本号）。
2. Pull 最新缓存（deepwiki 按需），`outline` → `read --section` 只读与旧笔记有出入的章节。
3. **清单类数据必须 GitHub API 实测，不要信 DeepWiki 生成摘要**——生成式文档滞后于仓库且会遗漏/改写清单。命令：
   - 文件原文：`curl.exe -sSL https://raw.githubusercontent.com/<owner>/<repo>/HEAD/<path>`
   - 目录列表：`curl.exe -sSL "https://api.github.com/repos/<owner>/<repo>/contents/<path>" | grep '"name"'`
   - 版本与元数据：`.../releases/latest`（tag_name）、repo 根 API（stargazers_count、pushed_at、license.spdx_id）。
4. 笔记头部保留初版日期并追加更新日期；清单变化写成「对照初版变化」段，让读者看到 diff 而不是只有新状态。

## 踩坑

- api.github.com 偶发 TLS 握手失败（curl schannel error 35）：`sleep 3` 后重试同一请求即可，是瞬时抖动，不是代理/配置问题。
- DeepWiki 缓存可能落在 junction 的真实路径下（看 stderr 打印的技能根真实路径），报 No cache 时以真实路径为准。
