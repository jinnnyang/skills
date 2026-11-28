#!/usr/bin/env python3
"""图片预处理（可选工具）：转 JPEG 并在必要时压到目标体积。

不是 ff.py 的必需依赖。agent 可以自己用图像库处理，也可以调这个脚本兜底。
依赖探测顺序：Pillow → ImageMagick(magick) → macOS sips → ffmpeg；全都没有则退出码 2。

用法：
  imgprep.py receipt.jpg                        → receipt-opt.jpg
  imgprep.py receipt.jpg --out ./small.jpg
  imgprep.py receipt.jpg --max-kb 150 --max-edge 1600
  imgprep.py ./photos --all                     → 批量处理目录
  imgprep.py receipt.jpg --info                 → 只报告，不处理
  imgprep.py receipt.jpg --force                → 合规也重新编码

退出码：0 成功 / 1 用法错误 / 2 无可用图像能力 / 3 部分失败 / 4 无文件可处理
"""
import io
import os
import shutil
import subprocess
import sys

RASTER_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif"}
SKIP_EXT = {".pdf", ".csv", ".txt", ".zip", ".html", ".xml", ".json"}
DEFAULT_MAX_KB = 150
DEFAULT_MAX_EDGE = 1600
DEFAULT_QUALITY = 85
MIN_QUALITY = 55

EXIT_OK, EXIT_USAGE, EXIT_NO_BACKEND, EXIT_PARTIAL, EXIT_NOTHING = 0, 1, 2, 3, 4


def eprint(*a):
    print(*a, file=sys.stderr)


def detect_backend():
    try:
        from PIL import Image  # noqa: F401
        return "pillow"
    except ImportError:
        pass
    if shutil.which("magick"):
        return "magick"
    if shutil.which("sips"):
        return "sips"
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    return None


def size_of(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def human(n):
    return f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB"


# ── Pillow ──
def proc_pillow(src, dst, max_kb, max_edge, quality, force):
    from PIL import Image
    img = Image.open(src)
    w, h = img.size
    orig_kb = size_of(src) / 1024
    need_resize = max(w, h) > max_edge

    if not force and not need_resize and orig_kb <= max_kb and src.lower().endswith((".jpg", ".jpeg")):
        return {"status": "skipped", "reason": f"已合规（{w}x{h}, {orig_kb:.0f} KB）"}

    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    if need_resize:
        img.thumbnail((max_edge, max_edge), Image.LANCZOS)

    q = quality
    while True:
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
        if len(buf.getvalue()) <= max_kb * 1024 or q <= MIN_QUALITY:
            break
        q -= 10 if q > 70 else 5

    data = buf.getvalue()
    if len(data) > max_kb * 1024:
        ratio = (max_kb * 1024 / len(data)) ** 0.5
        suggest = max(400, int(min(img.size) * ratio * 0.9))
        eprint(f"⚠ {os.path.basename(src)}：已到最低质量 q={q}，仍有 {len(data)/1024:.0f} KB"
               f"（目标 {max_kb} KB）。这类高频细节图靠降质量压不下去。"
               f"可改 --max-edge {suggest} 再试，或直接原样上传（体积由你决定）")
    with open(dst, "wb") as fh:
        fh.write(data)
    return {"status": "ok", "quality": q, "edge": max(img.size),
            "before": size_of(src), "after": len(data)}


# ── ImageMagick ──
def proc_magick(src, dst, max_kb, max_edge, quality, force):
    if not force and size_of(src) / 1024 <= max_kb and src.lower().endswith((".jpg", ".jpeg")):
        return {"status": "skipped", "reason": "已合规"}
    q = quality
    while True:
        subprocess.run(["magick", src, "-auto-orient", f"-resize>{max_edge}x{max_edge}",
                        "-strip", "-quality", str(q), dst], check=True,
                       capture_output=True, text=True)
        if size_of(dst) <= max_kb * 1024 or q <= MIN_QUALITY:
            break
        q -= 10 if q > 70 else 5
    return {"status": "ok", "quality": q, "before": size_of(src), "after": size_of(dst)}


# ── macOS sips ──
def proc_sips(src, dst, max_kb, max_edge, quality, force):
    if not force and size_of(src) / 1024 <= max_kb and src.lower().endswith((".jpg", ".jpeg")):
        return {"status": "skipped", "reason": "已合规"}
    fmt = "jpeg"
    args = ["sips", "-s", "format", fmt, "-s", "formatOptions", str(quality)]
    args += ["-Z", str(max_edge)]
    tmp = dst + ".tmp"
    subprocess.run(args + [src, "--out", tmp], check=True, capture_output=True, text=True)
    for q in (quality, 75, 65, 55):
        subprocess.run(["sips", "-s", "formatOptions", str(q), tmp, "--out", tmp],
                       check=True, capture_output=True, text=True)
        if size_of(tmp) <= max_kb * 1024:
            break
    shutil.move(tmp, dst)
    return {"status": "ok", "before": size_of(src), "after": size_of(dst)}


# ── ffmpeg ──
def proc_ffmpeg(src, dst, max_kb, max_edge, quality, force):
    if not force and size_of(src) / 1024 <= max_kb and src.lower().endswith((".jpg", ".jpeg")):
        return {"status": "skipped", "reason": "已合规"}
    # qscale 2..31，越大越小；把 quality 0-100 映射到 2..31
    qs = max(2, min(31, int(round(31 - (quality / 100) * 29))))
    while True:
        subprocess.run(["ffmpeg", "-y", "-i", src, "-vf",
                        f"scale='min({max_edge},iw)':'-2'", "-q:v", str(qs), dst],
                       check=True, capture_output=True, text=True)
        if size_of(dst) <= max_kb * 1024 or qs >= 20:
            break
        qs += 2
    return {"status": "ok", "qscale": qs, "before": size_of(src), "after": size_of(dst)}


BACKENDS = {"pillow": proc_pillow, "magick": proc_magick, "sips": proc_sips, "ffmpeg": proc_ffmpeg}


def info_backend(backend):
    if backend != "pillow":
        return None
    from PIL import Image
    return Image


def parse_args(argv):
    opts = {"max_kb": DEFAULT_MAX_KB, "max_edge": DEFAULT_MAX_EDGE, "quality": DEFAULT_QUALITY,
            "out": None, "force": False, "all": False, "info": False}
    files = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--max-kb", "--max-edge", "--quality", "--out"):
            if i + 1 >= len(argv):
                raise ValueError(f"{a} 缺少值")
            key = a.lstrip("-").replace("-", "_")
            val = argv[i + 1]
            opts[key] = val if key == "out" else int(val)
            i += 2
        elif a == "--force":
            opts["force"] = True; i += 1
        elif a == "--all":
            opts["all"] = True; i += 1
        elif a == "--info":
            opts["info"] = True; i += 1
        elif a in ("-h", "--help"):
            opts["help"] = True; i += 1
        elif a.startswith("-"):
            raise ValueError(f"未知选项 {a}")
        else:
            files.append(a); i += 1
    return files, opts


HELP = """图片预处理（可选工具，非 ff.py 必需依赖）

用法: imgprep.py <文件或目录> [选项]

选项:
  --max-kb N      目标体积上限，默认 150
  --max-edge N    长边上限，默认 1600
  --quality N     JPEG 初始质量，默认 85（超限自动降，最低 55）
  --out PATH      输出路径（单文件时可用）
  --all           目录模式：递归处理目录下所有光栅图
  --info          只报告尺寸与体积，不处理
  --force         合规也重新编码

默认输出: <原名>-opt.jpg（与源文件同目录）。
PDF / CSV 等非光栅文件会跳过，不做重编码。

退出码: 0 成功 / 1 用法错误 / 2 无可用图像能力 / 3 部分失败 / 4 无文件可处理
"""


def main(argv):
    try:
        files, opts = parse_args(list(argv))
    except ValueError as exc:
        eprint(f"错误：{exc}")
        return EXIT_USAGE
    if opts.get("help") or not files:
        print(HELP)
        return EXIT_OK if opts.get("help") else EXIT_USAGE

    targets = []
    for f in files:
        if os.path.isdir(f):
            if not opts["all"]:
                eprint(f"错误：{f} 是目录，需要 --all 才批量处理")
                return EXIT_USAGE
            for root, _dirs, names in os.walk(f):
                for nm in sorted(names):
                    ext = os.path.splitext(nm)[1].lower()
                    stem = os.path.splitext(nm)[0]
                    if stem.endswith("-opt"):      # 自己的产物，不重复处理
                        continue
                    if ext in RASTER_EXT:
                        targets.append(os.path.join(root, nm))
        elif os.path.isfile(f):
            targets.append(f)
        else:
            eprint(f"跳过（不存在）：{f}")

    if not targets:
        eprint("没有可处理的文件")
        return EXIT_NOTHING

    backend = detect_backend()
    if not backend:
        eprint("错误：没有可用的图像工具。")
        eprint("  安装任一即可：pip install pillow / brew install imagemagick / apt install imagemagick")
        eprint("  也可以让 agent 用自身图像能力处理；本脚本只是可选兜底。")
        return EXIT_NO_BACKEND

    if opts["info"]:
        fn = BACKENDS[backend]
        for t in targets:
            ext = os.path.splitext(t)[1].lower()
            if ext in SKIP_EXT:
                print(f"{t}\t非光栅文件，跳过")
                continue
            dims = ""
            if backend == "pillow":
                try:
                    from PIL import Image
                    with Image.open(t) as im:
                        dims = f"{im.size[0]}x{im.size[1]}"
                except Exception as exc:  # noqa: BLE001
                    dims = f"读取失败({type(exc).__name__})"
            print(f"{t}\t{dims}\t{human(size_of(t))}")
        return EXIT_OK

    fn = BACKENDS[backend]
    ok, skipped, failed = 0, 0, 0
    for t in targets:
        ext = os.path.splitext(t)[1].lower()
        if ext in SKIP_EXT:
            eprint(f"跳过（非光栅）：{t}")
            skipped += 1
            continue
        dst = opts["out"] or os.path.join(os.path.dirname(t) or ".",
                                          os.path.splitext(os.path.basename(t))[0] + "-opt.jpg")
        if len(targets) > 1 and opts["out"]:
            eprint("⚠ --out 只能用于单文件，批量模式改用默认命名")
            dst = os.path.join(os.path.dirname(t) or ".",
                               os.path.splitext(os.path.basename(t))[0] + "-opt.jpg")
        try:
            res = fn(t, dst, opts["max_kb"], opts["max_edge"], opts["quality"], opts["force"])
        except subprocess.CalledProcessError as exc:
            eprint(f"失败 {t}：{exc.stderr[:200] if exc.stderr else exc}")
            failed += 1
            continue
        except Exception as exc:  # noqa: BLE001
            eprint(f"失败 {t}：{type(exc).__name__}: {exc}")
            failed += 1
            continue

        if res["status"] == "skipped":
            eprint(f"跳过 {t}：{res.get('reason')}")
            skipped += 1
        else:
            ok += 1
            print(f"{t} → {dst}  {human(res['before'])} → {human(res['after'])}"
                  + (f"  (q={res.get('quality')})" if "quality" in res else ""))

    eprint(f"\n后端：{backend}　成功 {ok} / 跳过 {skipped} / 失败 {failed}")
    if failed:
        return EXIT_PARTIAL
    return EXIT_OK if ok else EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
