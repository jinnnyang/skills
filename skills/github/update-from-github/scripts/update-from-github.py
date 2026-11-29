#!/usr/bin/env python3
"""update-from-github — 把 GitHub 仓库子树镜像更新到本地目录。

适用场景：技能库、模板目录、配置目录等"从 GitHub 单向分发"的内容，本地有自定义
文件（config.json、数据文件等）需要保留，但又想随时对齐远端最新版本。

典型用法::

    # 在仓库子目录里直接跑（自动推断远端 URL、分支与子树路径）
    python update-from-github.py

    # 显式指定远端与本地，只看差异不动手
    python update-from-github.py --remote https://github.com/owner/repo/tree/main/skills/x --local ./x --dry-run

    # 确认无需询问，直接执行
    python update-from-github.py --yes

语义:
  - 远端子树（--remote 指向的 tree URL，或向上搜索 .git 自动推断）是唯一真源。
  - 本地与远端逐文件内容哈希比对；完全一致时输出"已是最新"退出。
  - 不一致时：全量备份本地目录 → 镜像覆盖（本地多出的文件会被删除）→
    列出仅存在于本地的文件（config/数据等）并提示备份位置，便于迁移。
  - --yes 跳过确认；--dry-run 只比对展示不做任何修改。

Windows 注意: 进程启动时所在的目录会被自身锁定，无法被本工具删除重建。
  请不要把 shell / 本进程停放在 --local 目录内运行；工具会在启动时提示，
  覆盖失败时会给出恢复指引（原状在自动备份里）。

退出码: 0 成功（含已是最新 / dry-run）；1 出错（网络、路径、目录被占用等）。
"""
import argparse, datetime, hashlib, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request, urllib.error

def die(msg, code=1):
    print("错误：" + msg, file=sys.stderr)
    sys.exit(code)

def gh_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "update-from-github"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def parse_remote_tree(url):
    m = re.match(r"^https://github\.com/([^/]+)/([^/]+?)(?:\.git)?(?:/tree/([^/]+)(?:/(.*))?)?/?$", url)
    if not m:
        die(f"无法解析 --remote：{url}\n需要形如 https://github.com/owner/repo/tree/branch/sub/path")
    owner, repo, branch, sub = m.groups()
    return owner, repo, branch or None, (sub or "").strip("/")

MAX_UPWARD = 6  # 向上搜索 .git 的层数限制：超限或到盘根即报错

def infer_from_local(local):
    d = os.path.abspath(local)
    repo_root = None
    for depth in range(MAX_UPWARD + 1):
        if os.path.isdir(os.path.join(d, ".git")):
            repo_root = d
            break
        parent = os.path.dirname(d)
        if parent == d:
            die(f"向上 {depth} 层已到盘根仍未找到 .git，无法推断 --remote；请在仓库内运行或显式传 --remote")
        d = parent
    if repo_root is None:
        die(f"向上搜索 {MAX_UPWARD} 层未找到 .git（深度限制），无法推断 --remote；请显式传 --remote 或在仓库内运行")
    def git(*a):
        p = subprocess.run(["git", "-C", repo_root, *a], capture_output=True, text=True)
        if p.returncode: die(f"git {' '.join(a)} 失败：{p.stderr.strip()}")
        return p.stdout.strip()
    origin = git("remote", "get-url", "origin")
    m = re.match(r"^git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$", origin) or \
        re.match(r"^https://github\.com/([^/]+)/([^/]+?)(?:\.git)?$", origin)
    if not m:
        die(f"origin 不是 GitHub 仓库：{origin}")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    if branch in ("HEAD", ""):
        die("当前处于 detached HEAD，无法确定分支；请先切到分支或显式传 --remote")
    rel = os.path.relpath(os.path.abspath(local), repo_root).replace("\\", "/")
    sub = "" if rel == "." else rel
    return f"https://github.com/{m.group(1)}/{m.group(2)}/tree/{branch}" + (f"/{sub}" if sub else ""), sub

def sha1_file(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def walk_files(root):
    out = {}
    base = os.path.abspath(root)
    for dp, dn, fn in os.walk(base):
        dn[:] = [x for x in dn if x != ".git"]
        for f in fn:
            fp = os.path.join(dp, f)
            rel = os.path.relpath(fp, base).replace("\\", "/")
            out[rel] = sha1_file(fp)
    return out

def main():
    ap = argparse.ArgumentParser(
        prog="update-from-github.py",
        description="把 GitHub 仓库子树镜像更新到本地目录：逐文件哈希比对，"
                    "一致则提示已是最新；不一致则全量备份本地后镜像覆盖，"
                    "并列出仅存在于本地的配置/数据文件供迁移。",
        epilog="""示例:
  %(prog)s                                        # 在仓库子目录里跑，自动推断远端
  %(prog)s --dry-run                              # 只看差异，不修改
  %(prog)s --yes                                  # 跳过确认直接执行
  %(prog)s --remote https://github.com/owner/repo/tree/main/path/to/dir \
            --local D:\\skills\\dir --yes         # 显式指定远端与本地

远端 URL 形如 https://github.com/<owner>/<repo>/tree/<branch>/<subpath>；
省略 --remote 时从 --local 向上搜索 .git（限 6 层），按 origin + 当前分支 +
本目录相对仓库根的路径自动拼接。本地多出的文件（config/数据等）会被删除，
全部保存在 <local>.bak-<时间戳> 备份目录中，更新后可从中迁移。""", 
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--remote", metavar="URL",
                    help="GitHub tree URL（github.com/<owner>/<repo>/tree/<branch>/<path>）；省略时从 --local 向上搜索 .git 自动推断")
    ap.add_argument("--local", metavar="DIR", default=os.getcwd(),
                    help="本地目标目录（默认：当前工作目录）")
    ap.add_argument("--dry-run", action="store_true",
                    help="只比对并展示将发生的变更，不做任何修改")
    ap.add_argument("--yes", "-y", action="store_true",
                    help="跳过交互确认，直接执行备份与覆盖")
    a = ap.parse_args()

    local = os.path.abspath(a.local)
    if not os.path.isdir(local):
        die(f"本地目录不存在：{local}")

    if a.remote:
        owner, repo, branch, sub = parse_remote_tree(a.remote)
        if not branch: die(f"--remote 缺少分支段（tree/<branch>）：{a.remote}")
    else:
        tree_url, sub = infer_from_local(local)
        owner, repo, branch, sub = parse_remote_tree(tree_url)
        print(f"推断远端：{tree_url}")

    print(f"本地目录：{local}\n远端子树：{owner}/{repo}@{branch}:{sub or '(根)'}")
    if os.path.normcase(os.getcwd()).startswith(os.path.normcase(local) + os.sep) or os.path.normcase(os.getcwd()) == os.path.normcase(local):
        print("提示：当前工作目录位于目标目录内。Windows 会锁定进程启动时所在的目录，"
              "覆盖将被拒绝；请先 cd 到该目录之外（如上级目录）再运行。")

    tmp = tempfile.mkdtemp(prefix="ufg-")
    try:
        tgz = os.path.join(tmp, "src.tar.gz")
        print("下载远端分支归档…")
        tgz_url = f"https://codeload.github.com/{owner}/{repo}/tar.gz/{branch}"
        # 用 curl 下载：本机 urllib SSL 证书链可能失败，curl 走系统证书与代理更稳
        cr = subprocess.run(["curl", "-sL", "--max-time", "120", tgz_url, "-o", tgz], capture_output=True, text=True)
        if cr.returncode or not os.path.exists(tgz) or os.path.getsize(tgz) == 0:
            die(f"下载失败（{tgz_url}）：{cr.stderr.strip()[:200] or '空响应'}")
        with tarfile.open(tgz) as tf: tf.extractall(tmp)
        roots = [d for d in os.listdir(tmp) if os.path.isdir(os.path.join(tmp, d)) and d != os.path.basename(tgz)]
        src_root = os.path.join(tmp, roots[0])
        remote_sub = os.path.normpath(os.path.join(src_root, sub)) if sub else src_root
        if sub and not os.path.isdir(remote_sub):
            die(f"远端子树不存在：{sub}（分支 {branch}）")

        local_f, remote_f = walk_files(local), walk_files(remote_sub)
        removed = sorted(set(local_f) - set(remote_f))
        added   = sorted(set(remote_f) - set(local_f))
        changed = sorted(k for k in set(local_f) & set(remote_f) if local_f[k] != remote_f[k])

        if not removed and not added and not changed:
            print("已是最新：本地与远端完全一致。")
            return 0

        print(f"\n差异：新增 {len(added)}，修改 {len(changed)}，本地多出（将被删除）{len(removed)}")
        for tag, lst in (("新增", added), ("修改", changed), ("删除", removed)):
            for f in lst[:15]: print(f"  [{tag}] {f}")
            if len(lst) > 15: print(f"  [{tag}] … 共 {len(lst)} 项")

        if a.dry_run:
            print("\n--dry-run：未做任何修改。")
            return 0

        if removed:
            print("\n注意：以下文件不在远端（本地配置/数据类文件）会被删除，已全部保存在备份中，"
                  "更新后可能需要迁移回：\n  " + "\n  ".join(removed[:20]) + ("\n  …" if len(removed) > 20 else ""))
        if not a.yes:
            ans = input(f"\n执行镜像覆盖（本地将被清空后重建，全量备份先行）？[y/N] ").strip().lower()
            if ans not in ("y", "yes"):
                print("已取消。"); return 0

        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        parent = os.path.dirname(local) or "."
        backup = os.path.join(parent, f"{os.path.basename(local)}.bak-{stamp}")
        print(f"备份 → {backup}")
        shutil.copytree(local, backup)

        # Windows：若当前进程 cwd 在被替换目录内，rmtree 会报 WinError 32；先把工作目录切走
        if os.getcwd() == local or os.getcwd().startswith(local + os.sep):
            os.chdir(parent)
            cwd_moved = True
        else:
            cwd_moved = False
        try:
            shutil.rmtree(local)
        except PermissionError:
            print("错误：目录被占用无法删除——你的终端（或本进程）停在这个目录里。", file=sys.stderr)
            print("请 cd 出该目录后重新运行；文件内容已清空，完整原状在备份中：" + str(backup), file=sys.stderr)
            print("（从备份恢复：复制备份目录内容回原处即可。）", file=sys.stderr)
            return 1
        shutil.copytree(remote_sub, local)
        print(f"完成：本地已镜像为远端 {branch}:{sub or '(根)'} 的内容。")
        if cwd_moved:
            print(f"（原工作目录已被重建，shell 的旧句柄可能仍指向已删除的目录；新目录：{local}）")
        if removed:
            print(f"⚠ 仅存在于本地的 {len(removed)} 个文件已被移除（config/数据等），"
                  f"如需迁移请从备份目录取回：{backup}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
